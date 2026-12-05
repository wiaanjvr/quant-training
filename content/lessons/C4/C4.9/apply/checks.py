import math

import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect, short
from screening import load, month_ends

COMPANIES, FILINGS, CLOSES, FX = load()
PANEL = CLOSES.loc[month_ends(CLOSES)]
FROZEN = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")
COLUMNS = ["mean", "t", "worst_month", "worst_12m", "max_drawdown", "positive_share"]


def reference_report(factors):
    """Each measure written out with explicit loops."""
    out = {}
    for name in factors.columns:
        r = [float(v) for v in factors[name] if not math.isnan(v)]
        n = len(r)
        m = sum(r) / n
        e = [v - m for v in r]
        lr = sum(v * v for v in e) + 2 * sum((1 - l / 4) * sum(e[t] * e[t - l] for t in range(l, n)) for l in (1, 2, 3))
        worst12 = min(math.prod(1 + v for v in r[i:i + 12]) - 1 for i in range(n - 11)) if n >= 12 else float("nan")
        level, peak, dd = 1.0, 1.0, 0.0
        for v in r:
            level *= 1 + v
            peak = max(peak, level)
            dd = min(dd, level / peak - 1)
        out[name] = {"mean": 12 * m, "t": m / math.sqrt(lr / n ** 2), "worst_month": min(r), "worst_12m": worst12,
                     "max_drawdown": dd, "positive_share": sum(v > 0 for v in r) / n}
    return pd.DataFrame(out).T[COLUMNS]


_CACHE = {}


def factors(s):
    if "f" not in _CACHE:
        got = s.call("style_factors", CLOSES, FILINGS)
        expect.true(isinstance(got, pd.DataFrame), f"`style_factors(closes, filings)` should return a DataFrame, but it returned {short(got)}.")
        expect.equal(sorted(got.columns), ["LOWVOL", "MOM", "QUAL"], what="sorted(style_factors(closes, filings).columns)")
        _CACHE["f"] = got
    return _CACHE["f"]


def column(s, name):
    got, ref = factors(s), FROZEN[name].dropna()
    defined = got[name].dropna()
    expect.equal(len(defined), len(ref), what=f'style_factors(closes, filings)["{name}"].count()')
    for day, value in ref.items():
        if day not in defined.index:
            raise CheckFailed(f'`style_factors(closes, filings)["{name}"]` has no value for {day.date()}. Date each row by '
                              "the month in which it is earned.")
        expect.close(defined.loc[day], value, tol=1e-9, what=f'style_factors(closes, filings).loc[{day.date()}, "{name}"]')


def report(s, data, label):
    got = s.call("factor_report", data)
    expect.true(isinstance(got, pd.DataFrame), f"`factor_report({label})` should return a DataFrame, but it returned {short(got)}.")
    expect.equal(list(got.columns), COLUMNS, what=f"list(factor_report({label}).columns)")
    expect.equal(list(got.index), list(data.columns), what=f"list(factor_report({label}).index)")
    ref = reference_report(data)
    for name in data.columns:
        for col in COLUMNS:
            expect.close(got.loc[name, col], ref.loc[name, col], rel=1e-9, tol=1e-12, what=f'factor_report({label}).loc["{name}", "{col}"]')


@check("The months: February 2022 to October 2026", concept="port.long_short_factors",
       feedback="One row per month earned, from the first month in which any of the three factors can be formed. "
       "QUAL's first portfolios need four quarters of filings, so its first months are NaN.")
def months(s):
    got = factors(s)
    expect.equal(pd.Timestamp(got.index[0]), pd.Timestamp("2022-02-28"), what="style_factors(closes, filings).index[0]")
    expect.equal(pd.Timestamp(got.index[-1]), pd.Timestamp("2026-10-30"), what="style_factors(closes, filings).index[-1]")
    expect.true(pd.isna(got["QUAL"].iloc[0]), f'`style_factors(...)["QUAL"]` should be NaN in February 2022, but it is {short(got["QUAL"].iloc[0])}.')


@check("MOM: winners minus losers", concept="port.momentum_factor",
       feedback="The 2x3 sort on size and 12-1 momentum, long the high (winners) and short the low (losers).")
def mom(s):
    column(s, "MOM")


@check("QUAL: robust minus weak profitability", concept="port.quality_factor",
       feedback="The 2x3 sort on size and trailing-twelve-month ROE, long the high and short the low.")
def qual(s):
    column(s, "QUAL")


@check("LOWVOL: long the low-volatility companies", concept="port.low_vol_factor",
       feedback="LOWVOL is the one factor long the low end of its signal: half (SL + BL) minus half (SH + BH) on "
       "volatility. Volatility must be reindexed to the month ends of the market-cap table before sorting.")
def lowvol(s):
    column(s, "LOWVOL")


@check("factor_report on the firm's six factors", concept="port.factor_crowding",
       feedback="Each measure on the factor's own months: the mean times 12, the mean over its Newey-West standard error, "
       "the worst month, the worst 12 consecutive months compounded, the deepest fall from a running peak, and the share "
       "of positive months.")
def report_frozen(s):
    report(s, FROZEN[["MKT_RF", "SMB", "HML", "MOM", "QUAL", "LOWVOL"]], "factors_monthly")


@check("A drawdown counts from the money first invested", category="edge", concept="port.factor_crowding",
       feedback="The running peak starts at the 1 invested before the first month, so a factor that loses in its first "
       "months has a drawdown from day one. Factors with different start dates are each measured on their own months.")
def report_edges(s):
    dates = pd.date_range("2020-01-31", periods=30, freq="ME")
    rng = np.random.default_rng(20261240)
    data = pd.DataFrame({"early_loss": np.r_[-0.04, -0.03, rng.normal(0.01, 0.02, 28)],
                         "late_start": np.r_[[np.nan] * 10, rng.normal(0.0, 0.03, 20)]}, index=dates)
    report(s, data, "two synthetic factors")


@check("No look-ahead", category="correctness", concept="port.long_short_factors",
       feedback="A month's factor returns may use prices and filings up to that month end only.")
def lookahead(s):
    player = s.fn("style_factors")

    def cut(panel):
        day = panel.index.max()
        return player(CLOSES[CLOSES.index <= day], FILINGS[FILINGS["published_on"] <= day])

    s.ns["__cut__"] = cut
    try:
        s.expect_no_lookahead("__cut__", PANEL)
    except CheckFailed as exc:
        raise CheckFailed(str(exc).replace("__cut__", "style_factors")) from None
    finally:
        s.ns.pop("__cut__", None)


@check("Nothing passed in is changed", category="quality", concept="ds.pandas_rolling",
       feedback="Drop NaN and compound into new objects; never fill or sort the caller's table in place.")
def no_mutation(s):
    s.expect_no_mutation("factor_report", FROZEN[["MOM", "QUAL"]].copy())
