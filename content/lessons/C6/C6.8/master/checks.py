import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

POS = pd.read_csv("farrington_positions.csv")
PRICES = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
FXL = pd.read_csv("fx_rates.csv", parse_dates=["date"])
CURVES = pd.read_csv("yield_curves.csv", parse_dates=["date"])
BONDS = pd.read_csv("bonds.csv").set_index("bond_id")
BR = pd.read_csv("bond_returns.csv", parse_dates=["date"]).set_index("date")
FIELDS = {"vol_unhedged": "number", "vol_hedge_rand": "number", "vol_hedge_dollar": "number", "vol_hedge_both": "number",
          "best_hedge": ("none", "rand", "dollar", "both"), "rand_hedge_cost": "number", "selloff_unhedged": "number",
          "selloff_hedged": "number"}
KEYS = ("volatility", "currency_share", "hedge_cost", "var_month")
USD = FXL.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
Y3 = CURVES[CURVES["tenor"] == "3M"].pivot(index="date", columns="currency", values="yield")
LAST = pd.Timestamp("2026-10-30")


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


def ref_shock(c, f, maturity, clean, settle, shift):
    t, cf, w = flows(c, f, maturity, settle)
    dirty = clean + 100 * c / f * (1 - w)
    price = lambda y: float((cf / (1 + y / f) ** (f * t)).sum())  # noqa: E731
    lo, hi = -0.2, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if price(mid) > dirty else (lo, mid)
    return price((lo + hi) / 2 + shift) / dirty - 1, dirty


def reference(values, local, currencies, base, hedge):
    """Arrays throughout: the mixed returns, the linear model with scaled exposures, the cost on the last date."""
    names = list(values.index)
    data = local[names].dropna()
    w = values.to_numpy(float) / values.sum()
    in_base = USD.div(USD[base], axis=0).pct_change().reindex(data.index)
    y3 = Y3.reindex(data.index)
    cols, foreign = [], sorted({currencies[n] for n in names} - {base})
    h = {c: hedge.get(c, 0.0) for c in foreign}
    for n in names:
        c, r = currencies[n], data[n].to_numpy()
        if c == base:
            cols.append(r)
        else:
            x = in_base[c].to_numpy()
            cols.append(h[c] * (r + (y3[base] - y3[c]).to_numpy() / 252) + (1 - h[c]) * ((1 + r) * (1 + x) - 1))
    port = np.column_stack(cols) @ w
    e = np.array([w[[currencies[n] == c for n in names]].sum() * (1 - h[c]) for c in foreign])
    J = np.column_stack([data.to_numpy()] + [in_base[c].to_numpy()[:, None] for c in foreign])
    S = np.cov(J, rowvar=False) * 252
    x = np.r_[w, e]
    var = x @ S @ x
    share = float((x * (S @ x))[len(names):].sum() / var)
    cost = sum(w[[currencies[n] == c for n in names]].sum() * h[c] * (y3[c].iloc[-1] - y3[base].iloc[-1]) for c in foreign)
    sd = port.std(ddof=1)
    return {"volatility": sd * math.sqrt(252), "currency_share": share, "hedge_cost": cost,
            "var_month": stats.norm.ppf(0.95) * sd * math.sqrt(21)}


def agrees(s, values, local, currencies, base, hedge, label):
    got = s.call("currency_risk", values, local, currencies, FXL, CURVES, base, hedge)
    expect.true(isinstance(got, dict) and all(k in got for k in KEYS),
                f"`currency_risk({label})` should return a dict with {', '.join(KEYS)}; it returned {short(got)}.")
    ref = reference(values, local, currencies, base, hedge)
    for k in KEYS:
        expect.close(float(got[k]), float(ref[k]), rel=1e-7, tol=1e-12, what=f'currency_risk({label})["{k}"]')


def family():
    gbp = USD.div(USD["GBP"], axis=0).loc[LAST]
    local, values = {}, {}
    for h, kind, c, q in POS[["holding", "kind", "currency", "quantity"]].itertuples(index=False):
        if kind == "share":
            local[h], values[h] = PRICES[h].pct_change(), q * PRICES.at[LAST, h] * gbp[c]
        else:
            b = BONDS.loc[h]
            _, dirty = ref_shock(b.coupon_rate, int(b.coupons_per_year), b.maturity_date, b.clean_price, "2026-10-30", 0.0)
            local[h], values[h] = BR[h], q * dirty / 100 * gbp[c]
    return pd.Series(values), pd.DataFrame(local), POS.set_index("holding")["currency"]


VALUES, LOCAL, CCY = family()


@check("The Farringtons, unhedged and with the rand hedged", concept="risk.currency_exposure",
       feedback="On the dates every held holding has a return: hedged returns r_L + (y_base - y_c) / 252, unhedged "
       "(1 + r_L)(1 + r_X) - 1, mixed by the hedge ratio; the linear model's currency exposures shrink by (1 - h); the cost "
       "is weight x h x (y_c - y_base) on the last date.")
def farringtons(s):
    agrees(s, VALUES, LOCAL, CCY, "GBP", {}, "farrington, ..., 'GBP', {}")
    agrees(s, VALUES, LOCAL, CCY, "GBP", {"ZAR": 1.0}, "farrington, ..., 'GBP', {'ZAR': 1.0}")


@check("A bond repriced after a shock", concept="risk.rate_sensitivity",
       feedback="Solve the bond's own yield from its clean price and accrued interest, then discount the same cash flows at "
       "that yield plus the shift: the change in the dirty price over the dirty price.")
def shock(s):
    b = BONDS.loc["VHB061"]
    for shift in (0.05, 0.01):
        got = s.call("bond_shock", b.coupon_rate, int(b.coupons_per_year), b.maturity_date, b.clean_price, "2026-10-30", shift)
        expect.close(float(got), ref_shock(b.coupon_rate, 2, b.maturity_date, b.clean_price, "2026-10-30", shift)[0], rel=1e-7,
                     what=f"bond_shock(VHB061, ..., {shift})")


@check("FINDINGS: the four choices and the sell-off", concept="fin.fx_hedging_intro",
       feedback="Each choice is currency_risk with full hedges of the named currencies; the best has the lowest volatility. "
       "The sell-off reprices each bond at its yield + 0.05: unhedged (1 + change) x 0.85 - 1 of its sterling value, "
       "hedged just the change.")
def findings(s):
    found = s.findings(FIELDS)
    vols = {}
    for key, name, hedge in (("vol_unhedged", "none", {}), ("vol_hedge_rand", "rand", {"ZAR": 1.0}),
                             ("vol_hedge_dollar", "dollar", {"USD": 1.0}), ("vol_hedge_both", "both", {"USD": 1.0, "ZAR": 1.0})):
        ref = reference(VALUES, LOCAL, CCY, "GBP", hedge)
        vols[name] = ref["volatility"]
        expect.close(found[key], ref["volatility"], rel=1e-7, what=f'FINDINGS["{key}"]')
    expect.equal(found["best_hedge"], min(vols, key=vols.get), what='FINDINGS["best_hedge"]')
    expect.close(found["rand_hedge_cost"], reference(VALUES, LOCAL, CCY, "GBP", {"ZAR": 1.0})["hedge_cost"], rel=1e-7,
                 what='FINDINGS["rand_hedge_cost"]')
    un = he = 0.0
    for h in ("VHB061", "VHB062"):
        b = BONDS.loc[h]
        ch, _ = ref_shock(b.coupon_rate, 2, b.maturity_date, b.clean_price, "2026-10-30", 0.05)
        un += VALUES[h] * ((1 + ch) * 0.85 - 1)
        he += VALUES[h] * ch
    expect.close(found["selloff_unhedged"], un, rel=1e-6, what='FINDINGS["selloff_unhedged"]')
    expect.close(found["selloff_hedged"], he, rel=1e-6, what='FINDINGS["selloff_hedged"]')


@check("The note", concept="risk.credit_exposure",
       feedback="report.md needs Method, Results and Limitations (at least 15 words each); Results must state the volatility "
       "unhedged and with the rand hedged, written from the computed values.")
def note(s):
    found = s.findings(FIELDS)
    s.report(["Method", "Results", "Limitations"], min_words=15)
    s.expect_figures_reported({"the unhedged volatility": found["vol_unhedged"], "the volatility with the rand hedged": found["vol_hedge_rand"]})


@check("Nothing it is given changes", category="quality", concept="fin.price_yield",
       feedback="Pivot, mix and compute on copies; the values, returns, currencies, rates, curves and hedge dict must come "
       "back unchanged.")
def no_mutation(s):
    s.expect_no_mutation("currency_risk", VALUES.copy(), LOCAL.copy(), CCY.copy(), FXL.copy(), CURVES.copy(), "GBP", {"ZAR": 0.5})


@check("Hidden check", hidden=True, category="correctness", concept="risk.currency_exposure",
       feedback="A hidden family in another base currency with a partial hedge, and returns with more columns than it holds: "
       "your figures differ from the reference. The base currency's price of a unit is usd_per_unit over the base's; a "
       "hedge ratio mixes the hedged and unhedged returns and scales the currency's exposure by (1 - h).")
def euro_family(s):
    h = pd.read_csv("holdings.csv").merge(pd.read_csv("accounts.csv"), on="account_id")
    q = h[h["client_id"] == "C019"].groupby(["ticker", "currency"], as_index=False)["quantity"].sum()
    eur = USD.div(USD["EUR"], axis=0).loc[LAST]
    values = pd.Series({t: n * PRICES.at[LAST, t] * eur[c] for t, c, n in q.itertuples(index=False)})
    ccy = pd.Series(dict(zip(q["ticker"], q["currency"])))
    local = PRICES.pct_change()
    agrees(s, values, local, ccy, "EUR", {"USD": 0.5}, "a hidden euro family, half hedged")


@check("Hidden check", hidden=True, category="edge", concept="fin.price_yield",
       feedback="Hidden bonds paying once a year, and one settling on its coupon date, shocked up and down: your repriced "
       "changes differ from the reference. Check the annual compounding, the coupon schedule, and that a coupon paid on "
       "the settle date is no longer a cash flow.")
def other_bonds(s):
    b = BONDS.loc["VHB010"]
    for shift in (-0.01, 0.03):
        got = s.call("bond_shock", b.coupon_rate, int(b.coupons_per_year), b.maturity_date, b.clean_price, "2026-10-30", shift)
        expect.close(float(got), ref_shock(b.coupon_rate, 1, b.maturity_date, b.clean_price, "2026-10-30", shift)[0], rel=1e-7,
                     what="bond_shock(a hidden euro bond)")
    got = s.call("bond_shock", 0.0325, 2, "2028-11-15", 99.97, "2026-05-15", 0.02)
    expect.close(float(got), ref_shock(0.0325, 2, "2028-11-15", 99.97, "2026-05-15", 0.02)[0], rel=1e-7,
                 what="bond_shock(a hidden bond settling on a coupon date)")
