import json
import math

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm

from vh_curves import TENORS, accrued_interest, bootstrap_curve, cash_flows, discount_factor, quotes_on


def bsm(kind, spot, strike, years, rate, vol, income):
    """Black-Scholes-Merton price and delta."""
    d1 = (math.log(spot / strike) + (rate - income + vol**2 / 2) * years) / (vol * math.sqrt(years))
    d2 = d1 - vol * math.sqrt(years)
    carry, disc = math.exp(-income * years), math.exp(-rate * years)
    if kind == "call":
        return spot * carry * norm.cdf(d1) - strike * disc * norm.cdf(d2), carry * norm.cdf(d1)
    return strike * disc * norm.cdf(-d2) - spot * carry * norm.cdf(-d1), -carry * norm.cdf(-d1)


def smile_vol(quotes, spot, years, rate, income, strike):
    """Implied volatility at `strike`, straight lines between the quotes' own implied volatilities."""
    sheet = quotes.sort_values("strike")
    vols = [brentq(lambda v: bsm(k, spot, K, years, rate, v, income)[0] - p, 1e-6, 5.0, xtol=1e-14)
            for K, k, p in zip(sheet["strike"], sheet["kind"], sheet["price"])]
    strikes = sheet["strike"].to_numpy(dtype=float)
    if not strikes[0] <= strike <= strikes[-1]:
        raise ValueError(f"strike {strike} is outside the quoted range")
    return float(np.interp(strike, strikes, vols))


def collar_value(spot, years, rate, income, put_strike, put_vol, call_strike, call_vol):
    """One share, a bought put and a sold call, each at its own volatility."""
    return (spot + bsm("put", spot, put_strike, years, rate, put_vol, income)[0]
            - bsm("call", spot, call_strike, years, rate, call_vol, income)[0])


family = json.load(open("penrose.json"))
SPOT, INCOME, GBP_PER_EUR = 46.14, 0.01, 0.8675617
SHARES = family["shares"]["quantity"]
T28, R28, T27, R27 = 650 / 365, 0.0253878, 364 / 365, 0.0233126
sheet28, sheet27 = pd.read_csv("hld_quotes_2028.csv"), pd.read_csv("hld_quotes_2027.csv")
put_vol = smile_vol(sheet28, SPOT, T28, R28, INCOME, 32.0)
call_vol = smile_vol(sheet28, SPOT, T28, R28, INCOME, 50.0)
value = lambda s: collar_value(s, T28, R28, INCOME, 32.0, put_vol, 50.0, call_vol)  # noqa: E731
delta = 1 + bsm("put", SPOT, 32.0, T28, R28, put_vol, INCOME)[1] - bsm("call", SPOT, 50.0, T28, R28, call_vol, INCOME)[1]
new_vol = smile_vol(sheet27, SPOT, T27, R27, INCOME, 41.5)
new_put = lambda s: bsm("put", s, 41.5, T27, R27, new_vol, INCOME)[0]  # noqa: E731
change = lambda move: SHARES * (value(SPOT * (1 + move)) - value(SPOT)) * GBP_PER_EUR  # noqa: E731

PART1 = {
    "put_vol": put_vol,
    "call_vol": call_vol,
    "position_value_gbp": SHARES * value(SPOT) * GBP_PER_EUR,
    "position_delta": SHARES * delta,
    "stress_minus_50_gbp": change(-0.5),
    "stress_minus_30_gbp": change(-0.3),
    "stress_plus_30_gbp": change(0.3),
    "new_put_vol": new_vol,
    "new_put_cost_eur": SHARES * new_put(SPOT),
    "new_put_cost_pct": new_put(SPOT) / SPOT / T27,
    "stress_minus_30_with_new_put_gbp": change(-0.3) + SHARES * (new_put(SPOT * 0.7) - new_put(SPOT)) * GBP_PER_EUR,
}
# today's Greeks of one share, the put and the call, for the Taylor estimate of the 30% fall and the vega
d1 = lambda strike, vol: (math.log(SPOT / strike) + (R28 - INCOME + vol**2 / 2) * T28) / (vol * math.sqrt(T28))  # noqa: E731
gamma = sum(sign * math.exp(-INCOME * T28) * norm.pdf(d1(k, v)) / (SPOT * v * math.sqrt(T28)) for k, v, sign in ((32.0, put_vol, 1), (50.0, call_vol, -1)))
vega = sum(sign * SPOT * math.exp(-INCOME * T28) * norm.pdf(d1(k, v)) * math.sqrt(T28) for k, v, sign in ((32.0, put_vol, 1), (50.0, call_vol, -1)))
move = -0.3 * SPOT
PART1["stress_minus_30_delta_gamma_gbp"] = SHARES * (delta * move + 0.5 * gamma * move**2) * GBP_PER_EUR
PART1["position_vega_eur"] = SHARES * vega


def _curve(quotes, shifts):
    moved = {tenor: value + (shifts or {}).get(tenor, 0.0) for tenor, value in quotes.items()}
    return bootstrap_curve(moved, "GBP")


def liabilities_value(bills, quotes, settle, shifts=None):
    """The bills discounted on the (shifted) sterling curve at calendar days / 365."""
    curve = _curve(quotes, shifts)
    years = [(pd.Timestamp(b["date"]) - pd.Timestamp(settle)).days / 365 for b in bills]
    return float(sum(b["amount"] * discount_factor(curve, t) for b, t in zip(bills, years)))


def _bond(bonds, bond_id, quotes, settle):
    """Times, flows and the Z-spread that reprices today's dirty price on today's curve."""
    row = bonds.set_index("bond_id").loc[bond_id]
    args = (row["coupon_rate"], int(row["coupons_per_year"]), row["maturity_date"], settle)
    times, flows = cash_flows(*args)
    dirty = row["clean_price"] + accrued_interest(*args)
    discounted = flows * discount_factor(_curve(quotes, None), times)
    spread = brentq(lambda s: float((discounted * np.exp(-s * times)).sum()) - dirty, -0.5, 2.0, xtol=1e-15)
    return times, flows, spread


def ladder_value(ladder, bonds, quotes, settle, shifts=None):
    """Each bond off the (shifted) curve at the Z-spread it has today."""
    curve = _curve(quotes, shifts)
    total = 0.0
    for holding in ladder:
        times, flows, spread = _bond(bonds, holding["bond_id"], quotes, settle)
        total += holding["face"] / 100 * float((flows * discount_factor(curve, times) * np.exp(-spread * times)).sum())
    return total


def dv01(value):
    """Loss for every quote up one basis point, as the average of the moves up and down."""
    return -(value({t: 1e-4 for t in TENORS}) - value({t: -1e-4 for t in TENORS})) / 2


SETTLE = "2026-10-30"
family = json.load(open("penrose.json"))
bonds = pd.read_csv("bonds.csv")
quotes = quotes_on(pd.read_csv("yield_curves.csv"), "GBP", SETTLE)
ladder, bills = family["ladder"], family["liabilities"]
ladder_at = lambda shifts: ladder_value(ladder, bonds, quotes, SETTLE, shifts)  # noqa: E731
bills_at = lambda shifts: liabilities_value(bills, quotes, SETTLE, shifts)  # noqa: E731
surplus_at = lambda shifts: ladder_at(shifts) - bills_at(shifts)  # noqa: E731

gap = dv01(ladder_at) - dv01(bills_at)
gilt_dv01 = dv01(lambda shifts: ladder_value([{"bond_id": "VHB019", "face": 100}], bonds, quotes, SETTLE, shifts))
steepener = {"3M": -0.005, "6M": -0.005, "1Y": -0.005, "2Y": -0.005, "5Y": 0.0, "10Y": 0.005, "30Y": 0.0075}
pd_by_bond = {}
for bond_id in ("VHB023", "VHB024"):
    times, _, spread = _bond(bonds, bond_id, quotes, SETTLE)
    pd_by_bond[bond_id] = 1 - math.exp(-spread / 0.6 * times[-1])

PART2 = {
    "liabilities_value": bills_at(None),
    "ladder_value": ladder_at(None),
    "surplus": surplus_at(None),
    "dv01_ladder": dv01(ladder_at),
    "dv01_liabilities": dv01(bills_at),
    "hedge_face_2033": -100 * gap / gilt_dv01,
    "parallel_up_surplus_change": surplus_at({t: 0.01 for t in TENORS}) - surplus_at(None),
    "parallel_down_surplus_change": surplus_at({t: -0.01 for t in TENORS}) - surplus_at(None),
    "parallel_up_dv01_estimate": -100 * gap,
    "steepener_surplus_change": surplus_at(steepener) - surplus_at(None),
    "fairlight_pd_2031": pd_by_bond["VHB024"],
    "credit_expected_loss": sum(h["face"] * 0.6 * pd_by_bond[h["bond_id"]] for h in ladder if h["bond_id"] in pd_by_bond),
}


def forward_rates(spot, base_quotes, base_currency, quote_quotes, quote_currency, settle, dates):
    """Covered interest parity on the two zero curves: spot x P_base(t) / P_quote(t)."""
    base_curve, quote_curve = bootstrap_curve(base_quotes, base_currency), bootstrap_curve(quote_quotes, quote_currency)
    out = []
    for day in dates:
        t = (pd.Timestamp(day) - pd.Timestamp(settle)).days / 365
        out.append(spot * discount_factor(base_curve, t) / discount_factor(quote_curve, t))
    return out


curves = pd.read_csv("yield_curves.csv")
income = family["euro_income"]
forwards = forward_rates(GBP_PER_EUR, quotes_on(curves, "EUR", SETTLE), "EUR", quotes_on(curves, "GBP", SETTLE), "GBP", SETTLE,
                         [x["date"] for x in income])
locked = sum(x["amount"] * f for x, f in zip(income, forwards))
at_spot = GBP_PER_EUR * sum(x["amount"] for x in income)

FINDINGS = {
    "income_locked_gbp": locked,
    "income_at_spot_gbp": at_spot,
    "hedge_carry_gbp": locked - at_spot,
    "fx_stress_income_unhedged_gbp": -0.1 * at_spot,
    "fx_stress_position_gbp": -0.1 * PART1["position_value_gbp"],
    "recommendation": "Keep the collar; decline the further put, which costs 12.8% a year to insure a band the collar mostly "
                      "covers; switch some 2033 gilts into shorter ones to match the bills; sell the euro salary forward.",
    "limitations": "Every figure is a model under one scenario at today's prices, not a forecast; the bank is a counterparty "
                   "to the collar, the ladder keeps the curve's shape and Fairlight's credit, and the share stays in euros.",
}

report = f"""# The Penrose family: exposures and hedges on 30 October 2026

## Exposures
Isobel Penrose holds 1,500,000 Halcyon shares under a collar of 32 puts bought and 50 calls sold to August 2028, worth
GBP {PART1['position_value_gbp']:,.0f} today at the bank's smile. The family's gilt ladder must pay school fees and care
costs; it is worth more than the bills by GBP {PART2['surplus']:,.0f}. Isobel's salary, EUR 1,200,000 over the next year,
is paid in euros while the family spends sterling.

## Hedges
The collar already floors the shares at 32. A further one-year put struck at 41.50 would cost EUR {PART1['new_put_cost_eur']:,.0f}.
Matching the ladder's rate risk to the bills would take a 2033 gilt trade of GBP {PART2['hedge_face_2033']:,.0f} face (negative:
a sale), more than the family holds, so a switch into shorter gilts is the practical route. Selling the four euro payments forward
locks in GBP {locked:,.0f}.

## Stresses
A 30% fall in Halcyon, with each strike's volatility unchanged, changes the position by GBP {PART1['stress_minus_30_gbp']:,.0f};
the collar's puts absorb most of the fall below 32. A 10% fall in the euro against sterling changes the position's sterling
value by GBP {FINDINGS['fx_stress_position_gbp']:,.0f}, and a designed steepener moves the ladder's surplus by
GBP {PART2['steepener_surplus_change']:,.0f}.

## Costs
The further put would cost {PART1['new_put_cost_pct'] * 100:.2f}% of the shares' value a year. The euro forwards carry
GBP {locked - at_spot:,.0f} against today's rate: the interest difference between sterling and euro deposits, not a fee and
not a forecast. Fairlight's two bonds carry a risk-neutral expected loss of GBP {PART2['credit_expected_loss']:,.0f}.

## Recommendation
{FINDINGS['recommendation']} Each of these removes a named risk at a stated cost, and each leaves something behind, which
the next section lists so that the family can decide with the whole picture in view.

## Limitations
{FINDINGS['limitations']} Volatilities, spreads and curves are today's marks and will move; the stresses are designed
scenarios, not the worst that could happen; the default probabilities are risk-neutral, not forecasts.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(report)
