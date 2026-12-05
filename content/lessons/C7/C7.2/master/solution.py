from datetime import date

import numpy as np
import pandas as pd
from scipy.optimize import brentq


def months_before(day, months):
    """The ISO date `months` calendar months before `day`, on the same day of the month."""
    start = date.fromisoformat(day)
    month, year = start.month - months, start.year
    while month < 1:
        month, year = month + 12, year - 1
    return date(year, month, start.day).isoformat()


def days_between(start, end):
    return (date.fromisoformat(end) - date.fromisoformat(start)).days


def coupon_schedule(coupons_per_year, maturity, settle):
    """The coupon dates after `settle` (to maturity) and the coupon date before them."""
    step = 12 // coupons_per_year
    dates = [maturity]
    while months_before(dates[-1], step) > settle:
        dates.append(months_before(dates[-1], step))
    dates.reverse()
    return dates, months_before(dates[0], step)


def cash_flows(coupon_rate, coupons_per_year, maturity, settle):
    """Times in years, (w + k) / f, and payments per 100 of the coupons after `settle`."""
    dates, previous = coupon_schedule(coupons_per_year, maturity, settle)
    w = days_between(settle, dates[0]) / days_between(previous, dates[0])
    times = (w + np.arange(len(dates))) / coupons_per_year
    flows = np.full(len(dates), 100 * coupon_rate / coupons_per_year)
    flows[-1] += 100.0
    return times, flows


def days_30_360(start, end):
    """Days from start to end with every month counted as 30 days (US bond basis)."""
    first, second = date.fromisoformat(start), date.fromisoformat(end)
    d1 = min(first.day, 30)
    d2 = min(second.day, 30) if d1 == 30 else second.day
    return 360 * (second.year - first.year) + 30 * (second.month - first.month) + (d2 - d1)


def accrued_interest(coupon_rate, coupons_per_year, maturity, settle, convention="ACT/ACT"):
    """Coupon earned since the previous coupon date, per 100 of face value."""
    dates, previous = coupon_schedule(coupons_per_year, maturity, settle)
    coupon = 100 * coupon_rate / coupons_per_year
    if convention == "ACT/ACT":
        return coupon * days_between(previous, settle) / days_between(previous, dates[0])
    if convention == "30/360":
        return coupon * days_30_360(previous, settle) / (360 / coupons_per_year)
    if convention == "ACT/365":
        return 100 * coupon_rate * days_between(previous, settle) / 365
    raise ValueError(f"unknown day-count convention {convention!r}")


def dirty_price(ytm, coupon_rate, coupons_per_year, maturity, settle):
    """Dirty price per 100 at one yield (a float) or many (an array), compounded f times a year."""
    times, flows = cash_flows(coupon_rate, coupons_per_year, maturity, settle)
    y = np.asarray(ytm, dtype=float)
    prices = (flows * (1 + y[..., None] / coupons_per_year) ** (-coupons_per_year * times)).sum(axis=-1)
    return float(prices) if prices.ndim == 0 else prices


def clean_price(ytm, coupon_rate, coupons_per_year, maturity, settle):
    """Dirty price less ACT/ACT accrued interest."""
    return dirty_price(ytm, coupon_rate, coupons_per_year, maturity, settle) - accrued_interest(
        coupon_rate, coupons_per_year, maturity, settle)


def yield_to_maturity(clean, coupon_rate, coupons_per_year, maturity, settle):
    """The yield at which the clean price is `clean` (C7.1), here by brentq on a wide bracket."""
    target = clean + accrued_interest(coupon_rate, coupons_per_year, maturity, settle)
    return brentq(lambda y: dirty_price(y, coupon_rate, coupons_per_year, maturity, settle) - target,
                  -0.9 * coupons_per_year, 10.0, xtol=1e-15)


def risk_measures(ytm, coupon_rate, coupons_per_year, maturity, settle):
    """Dirty price, Macaulay and modified duration (years), convexity (years squared) and DV01, per 100."""
    times, flows = cash_flows(coupon_rate, coupons_per_year, maturity, settle)
    growth = 1 + ytm / coupons_per_year
    pv = flows * growth ** (-coupons_per_year * times)
    dirty = pv.sum()
    macaulay = (times * pv).sum() / dirty
    modified = macaulay / growth
    convexity = (times * (times + 1 / coupons_per_year) * pv).sum() / dirty / growth**2
    return {"dirty": float(dirty), "macaulay": float(macaulay), "modified": float(modified),
            "convexity": float(convexity), "dv01": float(modified * dirty * 0.0001)}


CURRENCIES = ("USD", "GBP", "EUR", "ZAR")


def scenario_moves(market, start, end):
    """Currency to (change in the 2Y yield, change in the 10Y yield) from `start` to `end`."""
    rows = market.set_index("date")
    return {c: (float(rows.loc[end, f"yield_{c.lower()}_2y"] - rows.loc[start, f"yield_{c.lower()}_2y"]),
                float(rows.loc[end, f"yield_{c.lower()}_10y"] - rows.loc[start, f"yield_{c.lower()}_10y"]))
            for c in CURRENCIES}


def bond_move(moves, currency, years):
    """The 2Y move up to two years, the 10Y move from ten, linear in maturity between."""
    short, long = moves[currency]
    return float(np.interp(years, [2.0, 10.0], [short, long]))


def stress_accounts(accounts, bonds, settle, moves):
    """Each family's change in value when every bond's yield moves by its maturity's share of the scenario."""
    terms = bonds.set_index("bond_id")
    rows = {}
    for client_id, holding in accounts.groupby("client_id", sort=False):
        value = repriced = by_duration = by_convexity = 0.0
        for position in holding.itertuples():
            bond = terms.loc[position.bond_id]
            args = (bond["coupon_rate"], int(bond["coupons_per_year"]), bond["maturity_date"], settle)
            ytm = yield_to_maturity(bond["clean_price"], *args)
            measures = risk_measures(ytm, *args)
            times, _ = cash_flows(*args)
            dy = bond_move(moves, bond["currency"], times[-1])
            held = position.face / 100 * measures["dirty"]
            value += held
            repriced += position.face / 100 * dirty_price(ytm + dy, *args) - held
            by_duration += -measures["modified"] * dy * held
            by_convexity += (-measures["modified"] * dy + 0.5 * measures["convexity"] * dy**2) * held
        rows[client_id] = {"client": holding["client"].iloc[0], "currency": holding["currency"].iloc[0], "value": value,
                           "repriced": repriced, "duration_estimate": by_duration, "convexity_estimate": by_convexity}
    table = pd.DataFrame.from_dict(rows, orient="index")
    table.index.name = "client_id"
    return table


market = pd.read_csv("rate_shock_market.csv")
moves = scenario_moves(market, "2024-08-07", "2024-11-06")
stress = stress_accounts(pd.read_csv("bond_accounts.csv"), pd.read_csv("bonds.csv"), "2026-10-30", moves)
share = stress[["repriced", "duration_estimate", "convexity_estimate"]].div(stress["value"], axis=0)
worst = share["repriced"].idxmin()

lines = ["# Rate-shock stress of the families' bond accounts", "", "## Scenario", "",
         "The firm's rate-shock history (v1/environments) moves government yields between 7 August and 6 November 2024. "
         "Applied to the bonds held on 30 October 2026, each bond's yield rises by its currency's two-year change if it "
         "matures within two years, its ten-year change from ten years, and in proportion between:", ""]
for currency, (short, long) in moves.items():
    lines.append(f"- {currency}: two-year {short * 10_000:+.0f} bp, ten-year {long * 10_000:+.0f} bp")
lines += ["", "## Results", "", "| Account | Repriced | Duration only | Duration and convexity |", "|---|---|---|---|"]
for client_id, row in share.iterrows():
    lines.append(f"| {stress.loc[client_id, 'client']} | {row['repriced']:.1%} | {row['duration_estimate']:.1%} | {row['convexity_estimate']:.1%} |")
lines += ["", f"The largest loss is the {stress.loc[worst, 'client']}'s, {share.loc[worst, 'repriced']:.1%} of its value. "
          f"Duration alone misstates it by {share.loc[worst, 'duration_estimate'] - share.loc[worst, 'repriced']:.1%} of value "
          f"and duration with convexity by {share.loc[worst, 'convexity_estimate'] - share.loc[worst, 'repriced']:.1%}.", "",
          "## Limitations", "",
          "This is one scenario from an alternative history, not a forecast of what yields will do. It moves only two "
          "points of each government curve and interpolates between them; credit spreads, currencies and the passage of "
          "time are held still, and every bond's yield is assumed to move one for one with its government curve. A family that holds "
          "its bonds to maturity is still paid every promised coupon and repayment.", ""]
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write("\n".join(lines))

FINDINGS = {
    "worst_account": worst,
    "worst_loss": float(share.loc[worst, "repriced"]),
    "duration_error": float(share.loc[worst, "duration_estimate"] - share.loc[worst, "repriced"]),
    "convexity_error": float(share.loc[worst, "convexity_estimate"] - share.loc[worst, "repriced"]),
    "trust_duration_for_large_moves": False,
    "limitations": "One scenario from an alternative history, two points per curve, spreads and currencies held still; "
                   "a loss of market value, not of promised payments for a family that holds to maturity.",
}
print(open("report.md").read())
print(FINDINGS)
