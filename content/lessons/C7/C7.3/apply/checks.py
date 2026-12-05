import math

import numpy as np
import pandas as pd
from scipy.interpolate import CubicSpline
from scipy.optimize import brentq

from qcheck import check, expect, short

CURVES = pd.read_csv("yield_curves.csv")
BONDS = pd.read_csv("bonds.csv")
FREQ = {"USD": 2, "GBP": 2, "ZAR": 2, "EUR": 1}
BASIS = {"USD": 360, "EUR": 360, "GBP": 365, "ZAR": 365}
PAR = [("1Y", 1), ("2Y", 2), ("5Y", 5), ("10Y", 10), ("30Y", 30)]
ORDER = ["USD", "GBP", "EUR", "ZAR"]


def quotes(currency, day):
    rows = CURVES[(CURVES["currency"] == currency) & (CURVES["date"] == day)]
    return {t: float(y) for t, y in zip(rows["tenor"], rows["yield"])}


def factors(q, currency, par_fn=None):
    f, basis = FREQ[currency], BASIS[currency]
    par_fn = par_fn or (lambda t: float(np.interp(t, [p for _, p in PAR], [q[k] for k, _ in PAR])))
    out = {0.25: 1 / (1 + q["3M"] * 0.25 * 365 / basis), 0.5: 1 / (1 + q["6M"] * 0.5 * 365 / basis)}
    coupons = [] if f == 1 else [out[0.5]]
    for k in range(f, 30 * f + 1):
        c = par_fn(k / f) / f
        out[k / f] = (1 - c * math.fsum(coupons)) / (1 + c)
        coupons.append(out[k / f])
    return out


def disc(dfs, t):
    ts = [0.0] + sorted(dfs)
    lg = [0.0] + [math.log(dfs[u]) for u in sorted(dfs)]
    if t <= ts[-1]:
        return math.exp(np.interp(t, ts, lg))
    return math.exp(lg[-1] - (lg[-2] - lg[-1]) / (ts[-1] - ts[-2]) * (t - ts[-1]))


def bond_flows(r, settle):
    f, settle_ts, step = r.coupons_per_year, pd.Timestamp(settle), pd.DateOffset(months=12 // r.coupons_per_year)
    dates = [pd.Timestamp(r.maturity_date)]
    while dates[0] - step > settle_ts:
        dates.insert(0, dates[0] - step)
    w = (dates[0] - settle_ts).days / (dates[0] - (dates[0] - step)).days
    cf = np.full(len(dates), 100 * r.coupon_rate / f)
    cf[-1] += 100
    return (w + np.arange(len(dates))) / f, cf, 100 * r.coupon_rate / f * (1 - w)


@check("curve_shape: the slope and the three shapes", concept="fi.curve_shapes",
       feedback="The slope is the 10Y quote minus the 3M quote, in basis points. Normal above +25, inverted below -25, flat "
       "from -25 to +25.")
def shapes(s):
    for three_month, ten_year, shape in ((0.0330, 0.0405, "normal"), (0.0533, 0.0480, "inverted"), (0.0400, 0.0420, "flat"),
                                         (0.0400, 0.04249, "flat"), (0.0400, 0.03751, "flat"), (0.0400, 0.04252, "normal")):
        got = s.call("curve_shape", {"3M": three_month, "10Y": ten_year})
        expect.true(isinstance(got, tuple) and len(got) == 2, f"`curve_shape(quotes)` should return (shape, slope_bp); it returned {short(got)}.")
        expect.true(got[0] == shape, f"`curve_shape` with 3M {three_month} and 10Y {ten_year} gave {got[0]!r}; the rule gives {shape!r}.")
        expect.close(got[1], (ten_year - three_month) * 10_000, tol=1e-9, what=f"curve_shape(3M {three_month}, 10Y {ten_year})[1]")


@check("The four curves at the end of 2023 and today", concept="fi.curve_shapes",
       feedback="For each currency in the order USD, GBP, EUR, ZAR: bootstrap the curve on the date, then the slope and shape, "
       "the 2- and 10-year zero rates (-ln P / t) and the forward from 5 to 10 years.")
def summary(s):
    for day in ("2023-12-29", "2026-10-30"):
        got = s.call("curve_summary", CURVES, day)
        cols = ["slope_bp", "shape", "zero_2y", "zero_10y", "forward_5y5y"]
        expect.true(isinstance(got, pd.DataFrame) and list(got.columns) == cols and list(got.index) == ORDER,
                    f"`curve_summary(curves, '{day}')` should be indexed by USD, GBP, EUR, ZAR with columns {cols}; it returned {short(got)}.")
        for c in ORDER:
            q = quotes(c, day)
            dfs = factors(q, c)
            expect.close(got.loc[c, "slope_bp"], (q["10Y"] - q["3M"]) * 1e4, tol=1e-9, what=f"curve_summary(curves, '{day}').loc['{c}', 'slope_bp']")
            expect.close(got.loc[c, "zero_2y"], -math.log(dfs[2.0]) / 2, tol=1e-12, what=f"curve_summary(curves, '{day}').loc['{c}', 'zero_2y']")
            expect.close(got.loc[c, "zero_10y"], -math.log(dfs[10.0]) / 10, tol=1e-12, what=f"curve_summary(curves, '{day}').loc['{c}', 'zero_10y']")
            expect.close(got.loc[c, "forward_5y5y"], math.log(dfs[5.0] / dfs[10.0]) / 5, tol=1e-12,
                         what=f"curve_summary(curves, '{day}').loc['{c}', 'forward_5y5y']")
        expect.true(list(got["shape"]) == (["inverted", "inverted", "inverted", "normal"] if day == "2023-12-29" else ["normal"] * 4),
                    f"The shapes on {day} do not follow from the slopes.")


@check("Every government bond against its curve", concept="fi.bond_pricing",
       feedback="The market dirty price is the clean price plus ACT/ACT accrued. The curve dirty price discounts each payment "
       "at the curve's factor for its time. The yield gap is the market price's yield minus the curve price's yield (C7.1), "
       "in basis points: positive means the bond is cheap to the curve.")
def rich_cheap(s):
    got = s.call("rich_cheap", BONDS, CURVES, "2026-10-30")
    govs = BONDS[BONDS["kind"] == "government"]
    cols = ["currency", "market_dirty", "curve_dirty", "yield_gap_bp"]
    expect.true(isinstance(got, pd.DataFrame) and list(got.columns) == cols and list(got.index) == list(govs["bond_id"]),
                f"`rich_cheap(bonds, curves, '2026-10-30')` should have one row per government bond in file order and the columns {cols}; "
                f"it returned {short(got)}.")
    built = {c: factors(quotes(c, "2026-10-30"), c) for c in ORDER}
    for r in govs.itertuples():
        t, cf, acc = bond_flows(r, "2026-10-30")
        f = r.coupons_per_year
        model = sum(c * disc(built[r.currency], u) for u, c in zip(t, cf))
        yld = lambda p: brentq(lambda y: float((cf * (1 + y / f) ** (-f * t)).sum()) - p, -0.5, 2, xtol=1e-15)
        expect.close(got.loc[r.bond_id, "curve_dirty"], model, tol=1e-9, what=f"rich_cheap(...).loc['{r.bond_id}', 'curve_dirty']")
        expect.close(got.loc[r.bond_id, "market_dirty"], r.clean_price + acc, tol=1e-9, what=f"rich_cheap(...).loc['{r.bond_id}', 'market_dirty']")
        # two root-found yields, each to C7.1's eight decimal places: allow a thousandth of a basis point
        expect.close(got.loc[r.bond_id, "yield_gap_bp"], (yld(r.clean_price + acc) - yld(model)) * 1e4, tol=1e-3,
                     what=f"rich_cheap(...).loc['{r.bond_id}', 'yield_gap_bp']")


@check("The spline curve still reprices every quote", category="numerical", concept="fi.bootstrapping",
       feedback="Only the way par yields are filled in between the quotes changes: at the quoted maturities the par yields, and "
       "so the par bonds, are exactly as before. Use scipy.interpolate.CubicSpline on the five par quotes with bc_type='natural'.")
def spline_par(s):
    q = quotes("GBP", "2026-10-30")
    got = s.call("spline_curve", q, "GBP")
    expect.true(isinstance(got, pd.DataFrame) and list(got.columns) == ["t", "discount_factor", "zero_rate"],
                f"`spline_curve(quotes, 'GBP')` should return the same columns as bootstrap_curve; it returned {short(got)}.")
    dfs = dict(zip(got["t"], got["discount_factor"]))
    for tenor, years in PAR:
        value = q[tenor] / 2 * sum(dfs[k / 2] for k in range(1, 2 * years + 1)) + dfs[float(years)]
        expect.close(value, 1.0, tol=1e-12, what=f"a {tenor} sterling par bond on the spline curve, per 1 of face")


@check("The spline curve removes the forward jump", concept="fi.spot_forward_rates",
       feedback="Between the quotes, the spline's par yields differ from the straight lines. Check your factors against a natural "
       "cubic spline through (1, 2, 5, 10, 30) and the forwards either side of 10 years.")
def spline_values(s):
    for currency in ("USD", "ZAR"):
        q = quotes(currency, "2026-10-30")
        sp = CubicSpline([1, 2, 5, 10, 30], [q[k] for k, _ in PAR], bc_type="natural")
        ref = factors(q, currency, lambda t: float(sp(t)))
        got = s.call("spline_curve", q, currency)
        expect.seq_close(got["discount_factor"].to_numpy(), [ref[t] for t in sorted(ref)], tol=1e-12,
                         what=f"spline_curve({currency.lower()}_quotes, '{currency}')['discount_factor']")
        dfs = dict(zip(got["t"], got["discount_factor"]))
        jump = math.log(dfs[10.0] / dfs[10.5]) / 0.5 - math.log(dfs[9.5] / dfs[10.0]) / 0.5
        expect.true(abs(jump) < 0.001, f"On your {currency} spline curve the six-month forward still jumps by {jump * 1e4:.1f} bp at 10 years.")


@check("A curve file you have not seen, and the inputs left unchanged", category="edge", concept="fi.curve_shapes",
       feedback="Read every quote from the table you are given, for the date asked, and classify by the rule; do not change the "
       "tables passed in.")
def unseen(s):
    rows = []
    for currency, base in (("USD", 0.041), ("GBP", 0.038), ("EUR", 0.026), ("ZAR", 0.080)):
        for tenor, bump in (("3M", 0.0), ("6M", 0.0002), ("1Y", 0.0004), ("2Y", 0.0006), ("5Y", 0.0008), ("10Y", 0.0010), ("30Y", 0.0004)):
            rows.append({"date": "2027-01-29", "currency": currency, "tenor": tenor, "yield": base + bump})
    table = pd.DataFrame(rows)
    got = s.call("curve_summary", table, "2027-01-29")
    expect.true(list(got["shape"]) == ["flat"] * 4, f"Every curve in this table rises 10 bp from 3M to 10Y, which is flat; you gave {list(got['shape'])}.")
    for c in ORDER:
        q = {r["tenor"]: r["yield"] for r in rows if r["currency"] == c}
        expect.close(got.loc[c, "forward_5y5y"], math.log(factors(q, c)[5.0] / factors(q, c)[10.0]) / 5, tol=1e-12,
                     what=f"curve_summary(new table, '2027-01-29').loc['{c}', 'forward_5y5y']")
    s.expect_no_mutation("curve_summary", CURVES.copy(), "2026-10-30")
    s.expect_no_mutation("rich_cheap", BONDS.copy(), CURVES.copy(), "2026-10-30")


@check("A bond marked down is cheap to its curve", category="edge", concept="fi.ytm",
       feedback="A lower market price means a higher market yield, so the gap (market yield minus curve yield) rises: positive "
       "means cheap. The curve itself is built from the quotes alone, so it does not move when one bond's price does.")
def sign(s):
    changed = BONDS.copy()
    changed.loc[changed["bond_id"] == "VHB035", "clean_price"] -= 1.0
    before = s.call("rich_cheap", BONDS, CURVES, "2026-10-30")
    after = s.call("rich_cheap", changed, CURVES, "2026-10-30")
    expect.close(after.loc["VHB035", "curve_dirty"], before.loc["VHB035", "curve_dirty"], tol=1e-12, what="rich_cheap(marked down).loc['VHB035', 'curve_dirty']")
    expect.true(after.loc["VHB035", "yield_gap_bp"] - before.loc["VHB035", "yield_gap_bp"] > 10,
                "Marking VHB035 down by a point should raise its yield gap by about 15 bp; yours did not rise like that.")
