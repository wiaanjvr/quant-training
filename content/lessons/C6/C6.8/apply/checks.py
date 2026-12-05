import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

POS = pd.read_csv("farrington_positions.csv")
PRICES = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
FXL = pd.read_csv("fx_rates.csv", parse_dates=["date"])
CURVES = pd.read_csv("yield_curves.csv", parse_dates=["date"])
BONDS = pd.read_csv("bonds.csv").set_index("bond_id")
BR = pd.read_csv("bond_returns.csv", parse_dates=["date"]).set_index("date")
PD_1Y = pd.read_csv("rating_pd.csv").set_index("rating")["pd_1y"]
FIELDS = {k: "number" for k in ("value", "returns_used", "volatility_unhedged", "volatility_hedged", "currency_share",
                                 "hedge_cost", "dv01", "loss_100bp", "loss_100bp_approx", "spread_2036", "expected_loss",
                                 "implied_pd_2036")}
_rate = {(d, c): u for d, c, u in FXL[["date", "currency", "usd_per_unit"]].itertuples(index=False)}
_y3 = {(d, c): y for d, c, y in CURVES[CURVES["tenor"] == "3M"][["date", "currency", "yield"]].itertuples(index=False)}
CCY = POS.set_index("holding")["currency"]


def usd(d, c):
    return 1.0 if c == "USD" else _rate[(d, c)]


def ref_base(local, currencies, base, hedged):
    """Row by row with dictionaries of rates and yields."""
    dates = sorted(FXL["date"].unique())
    prev = {d: p for p, d in zip(dates[:-1], dates[1:])}
    out = {}
    for h in local.columns:
        c, col = currencies[h], {}
        for d, r in local[h].items():
            if c == base or pd.isna(r):
                col[d] = r
            elif hedged:
                col[d] = r + (_y3[(d, base)] - _y3[(d, c)]) / 252
            else:
                move = (usd(d, c) / usd(d, base)) / (usd(prev[d], c) / usd(prev[d], base)) - 1
                col[d] = (1 + r) * (1 + move) - 1
        out[h] = pd.Series(col)
    return pd.DataFrame(out)


LOCAL = pd.DataFrame({h: (PRICES[h].pct_change() if k == "share" else BR[h])
                      for h, k in zip(POS["holding"], POS["kind"])}).dropna()


def flows(c, f, maturity, settle):
    mat, s = pd.Timestamp(maturity), pd.Timestamp(settle)
    k, dates = 0, []
    while (d := mat - pd.DateOffset(months=12 // f * k)) > s:
        dates.append(d)
        k += 1
    dates = dates[::-1]
    w = (dates[0] - s).days / (dates[0] - d).days
    t = np.array([(w + i) / f for i in range(len(dates))])
    cf = np.full(len(dates), 100 * c / f)
    cf[-1] += 100
    return t, cf, w


def bond(h):
    b = BONDS.loc[h]
    f = int(b.coupons_per_year)
    t, cf, w = flows(b.coupon_rate, f, b.maturity_date, "2026-10-30")
    dirty = b.clean_price + 100 * b.coupon_rate / f * (1 - w)
    price = lambda y: float((cf / (1 + y / f) ** (f * t)).sum())  # noqa: E731
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if price(mid) > dirty else (lo, mid)
    y = (lo + hi) / 2
    pv = cf / (1 + y / f) ** (f * t)
    return {"dirty": dirty, "ytm": y, "D": float((t * pv).sum() / dirty / (1 + y / f)),
            "C": float((t * (t + 1 / f) * pv).sum() / dirty / (1 + y / f) ** 2), "T": float(t[-1]), "price": price}


LAST = pd.Timestamp("2026-10-30")
GBP_PER = {c: usd(LAST, c) / usd(LAST, "GBP") for c in ("USD", "ZAR", "GBP")}
RISK = {h: bond(h) for h in POS[POS["kind"] == "bond"]["holding"]}
VALUES = pd.Series({h: q * (PRICES.at[LAST, h] if k == "share" else RISK[h]["dirty"] / 100) * GBP_PER[c]
                    for h, k, c, q in POS[["holding", "kind", "currency", "quantity"]].itertuples(index=False)})
W = VALUES / VALUES.sum()


@check("Unhedged returns in sterling", concept="risk.currency_exposure",
       feedback="A foreign holding's sterling return compounds its local return with the day's change in the sterling price "
       "of its currency: (1 + r_L)(1 + r_X) - 1, never their sum. Sterling holdings are unchanged.")
def unhedged(s):
    got = s.call("base_returns", LOCAL, CCY, FXL, CURVES, "GBP")
    expect.true(isinstance(got, pd.DataFrame) and list(got.columns) == list(LOCAL.columns) and len(got) == len(LOCAL),
                f"`base_returns(local, currencies, fx_rates, curves, 'GBP')` should be shaped like local_returns; it is {short(got)}.")
    ref = ref_base(LOCAL, CCY, "GBP", False)
    for h in ("ALD", "VHB062", "GRB"):
        for i in (0, 100, -1):
            expect.close(float(got[h].iloc[i]), float(ref[h].iloc[i]), rel=1e-9, tol=1e-12, what=f"base_returns(...)[{h!r}].iloc[{i}]")


@check("Hedged returns pay the interest difference", concept="fin.fx_hedging_intro",
       feedback="Hedged, a foreign holding earns its local return plus (y_base - y_currency) / 252, with the two 3M yields of "
       "the same date: hedging a higher-yielding currency costs the gap (C1.6's forward premium).")
def hedged(s):
    got = s.call("base_returns", LOCAL, CCY, FXL, CURVES, "GBP", hedged=True)
    ref = ref_base(LOCAL, CCY, "GBP", True)
    for h in ("ALD", "VHB061", "STC"):
        for i in (0, -1):
            expect.close(float(got[h].iloc[i]), float(ref[h].iloc[i]), rel=1e-9, tol=1e-12, what=f"base_returns(..., hedged=True)[{h!r}].iloc[{i}]")


@check("Another base currency", category="edge", concept="fin.fx_return",
       feedback="For a euro investor, the euro price of a currency is usd_per_unit of that currency over usd_per_unit of EUR "
       "(the dollar's is 1 over EUR's). Holdings in the base currency are untouched.")
def euro_base(s):
    local = PRICES[["SLH", "ALD", "BWS"]].pct_change().iloc[1:]
    ccy = pd.Series({"SLH": "EUR", "ALD": "USD", "BWS": "GBP"})
    for hedge in (False, True):
        got = s.call("base_returns", local, ccy, FXL, CURVES, "EUR", hedged=hedge)
        ref = ref_base(local, ccy, "EUR", hedge)
        for h in local.columns:
            expect.close(float(got[h].std()), float(ref[h].std()), rel=1e-9, what=f"base_returns(... 'EUR', hedged={hedge})[{h!r}].std()")


@check("FINDINGS: value and the currency risk", concept="risk.currency_exposure",
       feedback="Weights are today's sterling values over the total, on the dates every holding has a return (from the 2036 "
       "bond's first). The currency share comes from the linear model's components; the hedge cost is the exposure times "
       "(foreign 3M yield - sterling 3M yield) on 30 October 2026, summed.")
def currency(s):
    found = s.findings(FIELDS)
    expect.close(found["value"], float(VALUES.sum()), kind="money", what='FINDINGS["value"]')
    expect.equal(int(found["returns_used"]), len(LOCAL), what='FINDINGS["returns_used"]')
    for key, hedge in (("volatility_unhedged", False), ("volatility_hedged", True)):
        port = ref_base(LOCAL, CCY, "GBP", hedge) @ W
        expect.close(found[key], float(port.std() * math.sqrt(252)), rel=1e-8, what=f'FINDINGS["{key}"]')
    gbp = {c: pd.Series({d: usd(d, c) / usd(d, "GBP") for d in sorted(FXL["date"].unique())}).pct_change() for c in ("USD", "ZAR")}
    X = np.column_stack([LOCAL.to_numpy()] + [gbp[c].reindex(LOCAL.index).to_numpy()[:, None] for c in ("USD", "ZAR")])
    e = [W[CCY == c].sum() for c in ("USD", "ZAR")]
    x = np.r_[W.to_numpy(), e]
    S = np.cov(X, rowvar=False) * 252
    sig = math.sqrt(x @ S @ x)
    comp = x * (S @ x) / sig
    expect.close(found["currency_share"], comp[-2:].sum() / sig, rel=1e-7, what='FINDINGS["currency_share"]')
    cost = sum(e[i] * (_y3[(LAST, c)] - _y3[(LAST, "GBP")]) for i, c in enumerate(("USD", "ZAR")))
    expect.close(found["hedge_cost"], cost, rel=1e-8, what='FINDINGS["hedge_cost"]')


@check("FINDINGS: rate sensitivity in sterling", concept="risk.rate_sensitivity",
       feedback="DV01 = modified duration x dirty value in sterling x 0.0001 for each bond, added. The repriced change discounts "
       "the same cash flows at ytm + 0.01; the approximation is -D x 0.01 + C x 0.01^2 / 2, times the value.")
def rates(s):
    found = s.findings(FIELDS)
    dv01 = sum(r["D"] * VALUES[h] * 1e-4 for h, r in RISK.items())
    exact = sum((r["price"](r["ytm"] + 0.01) / r["dirty"] - 1) * VALUES[h] for h, r in RISK.items())
    approx = sum((-r["D"] * 0.01 + 0.5 * r["C"] * 1e-4) * VALUES[h] for h, r in RISK.items())
    expect.close(found["dv01"], dv01, rel=1e-6, what='FINDINGS["dv01"]')
    expect.close(found["loss_100bp"], exact, rel=1e-6, what='FINDINGS["loss_100bp"]')
    expect.close(found["loss_100bp_approx"], approx, rel=1e-6, what='FINDINGS["loss_100bp_approx"]')


@check("FINDINGS: credit", concept="risk.credit_exposure",
       feedback="The spread is the 2036 bond's yield minus the rand par yield interpolated at its maturity (1Y to 30Y). The "
       "expected loss is PD(BB) x (sterling value - 40% of face in sterling) for each bond; the implied default rate is the "
       "spread over (1 - 0.40).")
def credit(s):
    found = s.findings(FIELDS)
    par = CURVES[(CURVES["date"] == LAST) & (CURVES["currency"] == "ZAR")].set_index("tenor")["yield"]
    r = RISK["VHB062"]
    spread = r["ytm"] - float(np.interp(r["T"], [1, 2, 5, 10, 30], [par[k] for k in ("1Y", "2Y", "5Y", "10Y", "30Y")]))
    expect.close(found["spread_2036"], spread, tol=1e-8, what='FINDINGS["spread_2036"]')
    face = POS.set_index("holding")["quantity"]
    el = sum(PD_1Y[BONDS.at[h, "rating"]] * (VALUES[h] - 0.40 * face[h] * GBP_PER["ZAR"]) for h in RISK)
    expect.close(found["expected_loss"], el, rel=1e-6, what='FINDINGS["expected_loss"]')
    expect.close(found["implied_pd_2036"], spread / 0.6, tol=1e-8, what='FINDINGS["implied_pd_2036"]')


@check("The note for the adviser", concept="risk.currency_exposure",
       feedback="report.md needs Method, Results and Limitations (at least 15 words each); Results must state the "
       "unhedged and hedged volatilities, written from the computed values.")
def note(s):
    found = s.findings(FIELDS)
    s.report(["Method", "Results", "Limitations"], min_words=15)
    s.expect_figures_reported({"the unhedged volatility": found["volatility_unhedged"],
                               "the hedged volatility": found["volatility_hedged"]})


@check("Nothing it is given changes", category="quality", concept="port.contribution",
       feedback="Pivot and compute on copies: the returns, currencies, rates and curves must come back unchanged.")
def no_mutation(s):
    s.expect_no_mutation("base_returns", LOCAL.copy(), CCY.copy(), FXL.copy(), CURVES.copy(), "GBP")
