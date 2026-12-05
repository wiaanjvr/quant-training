import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

BONDS = pd.read_csv("bonds.csv").set_index("bond_id")
CURVES = pd.read_csv("yield_curves.csv")
TODAY = CURVES[CURVES["date"] == "2026-10-30"]
NAV = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
FX = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")


def flows(c, f, maturity, settle):
    """Coupon dates with pandas offsets, stepping back from maturity."""
    mat, s = pd.Timestamp(maturity), pd.Timestamp(settle)
    k, dates = 0, []
    while True:
        d = mat - pd.DateOffset(months=12 // f * k)
        if d <= s:
            prev = d
            break
        dates.append(d)
        k += 1
    dates = dates[::-1]
    w = (dates[0] - s).days / (dates[0] - prev).days
    t = np.array([(w + i) / f for i in range(len(dates))])
    cf = np.array([100 * c / f] * len(dates))
    cf[-1] += 100
    return t, cf, w


def ref_price(c, f, maturity, settle, y):
    t, cf, _ = flows(c, f, maturity, settle)
    return float(sum(x / (1 + y / f) ** (f * tt) for x, tt in zip(cf, t)))


def ref_risk(c, f, maturity, clean, settle):
    t, cf, w = flows(c, f, maturity, settle)
    acc = 100 * c / f * (1 - w)
    dirty = clean + acc
    lo, hi = -0.5, 1.0
    for _ in range(200):                                   # bisection, as C1.5 taught
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if ref_price(c, f, maturity, settle, mid) > dirty else (lo, mid)
    y = (lo + hi) / 2
    pv = cf / (1 + y / f) ** (f * t)
    return {"accrued": acc, "dirty": dirty, "ytm": y, "duration": float((t * pv).sum() / dirty / (1 + y / f)),
            "convexity": float((t * (t + 1 / f) * pv).sum() / dirty / (1 + y / f) ** 2), "maturity": float(t[-1])}


def compare_risk(s, c, f, maturity, clean, settle, label):
    got = s.call("bond_risk", c, f, maturity, clean, settle)
    keys = ("accrued", "dirty", "ytm", "duration", "convexity", "maturity")
    expect.true(isinstance(got, dict) and all(k in got for k in keys),
                f"`bond_risk({label})` should return a dict with {', '.join(keys)}; it returned {short(got)}.")
    ref = ref_risk(c, f, maturity, clean, settle)
    expect.close(float(got["accrued"]), ref["accrued"], tol=1e-9, what=f'bond_risk({label})["accrued"]')
    expect.close(float(got["dirty"]), ref["dirty"], tol=1e-9, what=f'bond_risk({label})["dirty"]')
    expect.close(float(got["ytm"]), ref["ytm"], tol=1e-9, what=f'bond_risk({label})["ytm"]')
    for key in ("duration", "convexity", "maturity"):
        expect.close(float(got[key]), ref[key], rel=1e-6, what=f'bond_risk({label})["{key}"]')
    return got


@check("The 2046 gilt: yield, duration and convexity", concept="risk.rate_sensitivity",
       feedback="Accrued interest is 100 c / f x (1 - w), ACT/ACT within the period; the yield makes the discounted flows equal "
       "the dirty price; duration and convexity are measured on the dirty price at that yield, per year of t.")
def gilt(s):
    b = BONDS.loc["VHB021"]
    compare_risk(s, b.coupon_rate, int(b.coupons_per_year), b.maturity_date, b.clean_price, "2026-10-30", "the 2046 gilt")


@check("Duration and convexity agree with repricing", category="numerical", concept="fin.price_yield",
       feedback="Duration is minus the proportional change in the dirty price per unit of yield, and convexity the second "
       "difference over the price. If yours disagree with dirty_price bumped by a basis point, check t_k and the 1 + y/f "
       "factors.")
def by_repricing(s):
    b = BONDS.loc["VHB062"]
    got = s.call("bond_risk", b.coupon_rate, int(b.coupons_per_year), b.maturity_date, b.clean_price, "2026-10-30")
    y, h = float(got["ytm"]), 1e-4
    p = [ref_price(b.coupon_rate, 2, b.maturity_date, "2026-10-30", y + d) for d in (-h, 0.0, h)]
    expect.close(float(got["duration"]), -(p[2] - p[0]) / (2 * h * p[1]), rel=1e-5, what="bond_risk(VHB062)['duration'] against repricing")
    expect.close(float(got["convexity"]), (p[2] - 2 * p[1] + p[0]) / (h * h * p[1]), rel=1e-4, what="bond_risk(VHB062)['convexity'] against repricing")


@check("An annual euro bond, and a coupon paid on the settle date", category="edge", concept="fin.price_yield",
       feedback="EUR bonds pay once a year. A coupon falling on the settlement date has been paid: the next one is a full "
       "period away (w = 1) and there is no accrued interest.")
def edge_dates(s):
    b = BONDS.loc["VHB009"]
    compare_risk(s, b.coupon_rate, int(b.coupons_per_year), b.maturity_date, b.clean_price, "2026-10-30", "a euro bond")
    for y in (0.03, 0.06):
        expect.close(float(s.call("dirty_price", 0.045, 2, "2031-06-15", "2026-06-15", y)),
                     ref_price(0.045, 2, "2031-06-15", "2026-06-15", y), rel=1e-11,
                     what=f'dirty_price(0.045, 2, "2031-06-15", "2026-06-15", {y})')
    got = s.call("bond_risk", 0.045, 2, "2031-06-15", 98.0, "2026-06-15")
    expect.close(float(got["accrued"]), 0.0, tol=1e-12, what='bond_risk(..., settle on a coupon date)["accrued"]')


@check("Spreads over the government curve", concept="fin.credit_ratings",
       feedback="Interpolate the 1Y, 2Y, 5Y, 10Y and 30Y par yields linearly at the bond's maturity, flat beyond the ends; "
       "the money-market 3M and 6M rates are not par yields. The spread is the bond's yield minus that.")
def spreads(s):
    par = TODAY[TODAY["currency"] == "GBP"].set_index("tenor")["yield"].to_dict()
    xs, ys = [1, 2, 5, 10, 30], [par[k] for k in ("1Y", "2Y", "5Y", "10Y", "30Y")]
    for ytm, T in ((0.0550, 12.005), (0.0821, 4.755), (0.0400, 0.6), (0.0420, 34.0)):
        expect.close(float(s.call("government_spread", ytm, T, par)), ytm - float(np.interp(T, xs, ys)), tol=1e-12,
                     what=f"government_spread({ytm}, {T}, gbp_par_yields)")


@check("Expected loss", concept="risk.credit_exposure",
       feedback="PD x (what the holding is worth now - what default would return, 40% of face). The recovery is on face, not "
       "on the price.")
def expected(s):
    expect.close(float(s.call("expected_loss", 1_011_345.0, 1_000_000, 0.035)), 0.035 * (1_011_345 - 400_000), rel=1e-12,
                 what="expected_loss(1_011_345, 1_000_000, 0.035)")
    expect.close(float(s.call("expected_loss", 950_000.0, 1_000_000, 0.008, 0.25)), 0.008 * (950_000 - 250_000), rel=1e-12,
                 what="expected_loss(950_000, 1_000_000, 0.008, 0.25)")


@check("Assets and currencies add up to the volatility", concept="risk.currency_exposure",
       feedback="Stack the local returns and the currency returns, exposures [weights; summed weights per currency], one "
       "covariance x 252 on the common dates; components x (S x) / sigma. The holdings' components and the currencies' "
       "must add up to sigma.")
def split(s):
    usd = FX.assign(USD=1.0)
    fx = pd.DataFrame({"USD": (usd["USD"] / usd["GBP"]).pct_change(), "EUR": (usd["EUR"] / usd["GBP"]).pct_change()})
    local = NAV[["MWEI", "SGBE", "CPIT"]].pct_change()
    weights = pd.Series({"MWEI": 0.5, "SGBE": 0.3, "CPIT": 0.2})
    ccy = pd.Series({"MWEI": "USD", "SGBE": "USD", "CPIT": "GBP"})
    got = s.call("currency_split", weights, local, fx, ccy)
    expect.true(isinstance(got, dict) and {"volatility", "assets", "currencies"} <= set(got),
                f"`currency_split(...)` should return a dict with volatility, assets and currencies; it returned {short(got)}.")
    data = pd.concat([local, fx], axis=1).dropna().to_numpy()
    x = np.array([0.5, 0.3, 0.2, 0.8, 0.0])
    S = np.cov(data, rowvar=False) * 252
    sigma = math.sqrt(x @ S @ x)
    comp = x * (S @ x) / sigma
    expect.close(float(got["volatility"]), sigma, rel=1e-9, what='currency_split(...)["volatility"]')
    expect.close(float(got["assets"]), comp[:3].sum(), rel=1e-8, what='currency_split(...)["assets"]')
    expect.close(float(got["currencies"]["USD"]), comp[3], rel=1e-8, what='currency_split(...)["currencies"]["USD"]')
    expect.close(float(got["currencies"].get("EUR", 0.0)), 0.0, tol=1e-12, what='currency_split(...)["currencies"]["EUR"] (no euro holdings)')


@check("Nothing it is given changes", category="quality", concept="fin.fx_return",
       feedback="Join, group and reindex copies: the weights, returns and currencies must come back unchanged.")
def no_mutation(s):
    usd = FX.assign(USD=1.0)
    fx = pd.DataFrame({"USD": (usd["USD"] / usd["GBP"]).pct_change()})
    s.expect_no_mutation("currency_split", pd.Series({"MWEI": 0.6, "CPIT": 0.4}), NAV[["MWEI", "CPIT"]].pct_change(), fx,
                         pd.Series({"MWEI": "USD", "CPIT": "GBP"}))
