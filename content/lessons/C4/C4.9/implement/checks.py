import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect, short
from screening import load, month_ends

COMPANIES, FILINGS, CLOSES, FX = load()
ENDS = month_ends(CLOSES)
MONTH_END = CLOSES.loc[ENDS]
_v = MONTH_END.to_numpy()
RETURNS = pd.DataFrame(CLOSES.ffill().loc[ENDS].iloc[1:].to_numpy() / _v[:-1] - 1, index=ENDS[1:], columns=CLOSES.columns)


def reference_momentum():
    out = np.full(_v.shape, np.nan)
    out[12:] = _v[11:-1] / _v[:-12] - 1
    return pd.DataFrame(out, index=ENDS, columns=CLOSES.columns)


def reference_volatility():
    r = RETURNS.to_numpy()
    out = np.full(r.shape, np.nan)
    for i in range(11, len(r)):
        window = r[i - 11:i + 1]
        ok = ~np.isnan(window).any(axis=0)
        out[i, ok] = window[:, ok].std(axis=0, ddof=1)
    return pd.DataFrame(out, index=RETURNS.index, columns=RETURNS.columns)


def reference_profitability(closes, filings):
    """For each month end: the latest known quarter P, then the in-force versions of P, P-1, P-2 and P-3 looked up by
    their exact quarter-end dates."""
    rows = {}
    for date in month_ends(closes):
        known = filings[filings["published_on"] <= date].sort_values(["published_on", "filing_id"])
        versions = known.groupby(["company_id", "period_end"]).nth(-1).set_index(["company_id", "period_end"])
        latest = versions.reset_index().groupby("company_id")["period_end"].max()
        total = pd.Series(0.0, index=latest.index)
        ok = pd.Series(True, index=latest.index)
        for q in range(4):
            wanted = pd.MultiIndex.from_arrays([latest.index, (latest - pd.offsets.QuarterEnd(q)).to_numpy()]) if q else \
                pd.MultiIndex.from_arrays([latest.index, latest.to_numpy()])
            ni = versions["net_income_m"].reindex(wanted).to_numpy()
            ok &= ~np.isnan(ni)
            total += np.nan_to_num(ni)
        equity = versions["total_equity_m"].reindex(pd.MultiIndex.from_arrays([latest.index, latest.to_numpy()])).to_numpy()
        roe = pd.Series(np.where(ok & (equity > 0), total / equity, np.nan), index=latest.index)
        rows[date] = roe.reindex(closes.loc[date].dropna().index)
    return pd.DataFrame(rows).T.reindex(columns=closes.columns)


MOM, VOL, ROE = reference_momentum(), reference_volatility(), reference_profitability(CLOSES, FILINGS)
_CACHE = {}


def table(s, name, *args, label):
    if name not in _CACHE:
        got = s.call(name, *args)
        expect.true(isinstance(got, pd.DataFrame), f"`{name}({label})` should return a DataFrame, but it returned {short(got)}.")
        _CACHE[name] = got
    return _CACHE[name]


def compare(got, ref, what):
    got = got.reindex(index=ref.index, columns=ref.columns)
    expect.equal(int(got.notna().sum().sum()), int(ref.notna().sum().sum()), what=f"the number of defined values in {what}")
    worst = float(np.nanmax(np.abs(got.to_numpy() - ref.to_numpy())))
    expect.true(worst < 1e-9, f"`{what}` differs from the reference by up to {worst:.3g} somewhere in the table.")


def cell(got, day, company, what):
    try:
        return got.loc[pd.Timestamp(day), company]
    except KeyError:
        raise CheckFailed(f"`{what}` has no row for {day} or no column for company_id {company}.") from None


@check("momentum: one month ago over twelve months ago", concept="port.momentum_factor",
       feedback="12-1 momentum skips the latest month: at month end t it divides the close one month end earlier by the "
       "close twelve month ends earlier. Including the latest month, or using eleven months, changes every value.")
def momentum_values(s):
    got = table(s, "momentum", MONTH_END, label="month_end_closes")
    expect.close(cell(got, "2024-06-28", 3, "momentum(month_end_closes)"), MOM.loc["2024-06-28", 3], tol=1e-12,
                 what="momentum(month_end_closes).loc[2024-06-28, 3]")
    compare(got, MOM, "momentum(month_end_closes)")


@check("volatility: twelve complete months, sample standard deviation", concept="port.low_vol_factor",
       feedback="Use the 12 monthly returns ending at each month end, the sample standard deviation (ddof=1), and NaN "
       "unless all 12 exist.")
def volatility_values(s):
    got = table(s, "volatility", RETURNS, label="returns")
    compare(got, VOL, "volatility(returns)")


@check("profitability: four quarters, each as it was known", concept="port.quality_factor",
       feedback="Sum the net income of the latest known quarter and the three before it, each in the version published "
       "last on or before the month end, and divide by the latest quarter's equity.")
def profitability_values(s):
    got = table(s, "profitability", CLOSES, FILINGS, label="closes, filings")
    expect.close(cell(got, "2025-07-31", 245, "profitability(closes, filings)"), (33.89 + 33.43 + 26.48 + 23.41) / 1227.26,
                 rel=1e-9, what="profitability(closes, filings).loc[2025-07-31, 245]")
    compare(got, ROE, "profitability(closes, filings)")


@check("A restated old quarter counts from the day it is published", category="edge", concept="port.quality_factor",
       feedback="WLBE restated its fourth quarter of 2024, from a profit of 33.43m to a loss of 39.48m, on 11 August 2025. "
       "Its trailing sum on 31 July 2025 uses the original, and on 29 August 2025 the restatement, although the latest "
       "quarter is the same on both dates.")
def restated_old_quarter(s):
    got = table(s, "profitability", CLOSES, FILINGS, label="closes, filings")
    expect.close(cell(got, "2025-08-29", 245, "profitability(closes, filings)"), (33.89 - 39.48 + 26.48 + 23.41) / 1227.26,
                 rel=1e-9, what="profitability(closes, filings).loc[2025-08-29, 245]")


@check("A missing quarter leaves no figure", category="edge", concept="port.quality_factor",
       feedback="GRSS never filed its third quarter of 2022. Until four consecutive quarters are known again, it has no "
       "trailing-twelve-month figure: three quarters, or four that skip one, are not a year.")
def missing_quarter(s):
    got = table(s, "profitability", CLOSES, FILINGS, label="closes, filings")
    for day in ("2023-02-28", "2023-08-31"):
        value = cell(got, day, 1184, "profitability(closes, filings)")
        expect.true(pd.isna(value), f"`profitability(closes, filings).loc[{day}, 1184]` should be NaN, but it is {short(value)}.")


@check("No look-ahead in momentum or volatility", category="correctness", concept="port.momentum_factor",
       feedback="A month end's signal may use closes and returns up to that month end only.")
def price_lookahead(s):
    s.expect_no_lookahead("momentum", MONTH_END)
    s.expect_no_lookahead("volatility", RETURNS)


@check("No look-ahead in profitability", category="correctness", concept="port.quality_factor",
       feedback="Each month end's value must use the filings published on or before it, in the versions in force then. "
       "Joining on period_end, or summing final restated figures, uses information that arrived later.")
def filings_lookahead(s):
    player = s.fn("profitability")

    def cut(panel):
        day = panel.index.max()
        return player(CLOSES[CLOSES.index <= day], FILINGS[FILINGS["published_on"] <= day])

    s.ns["__cut__"] = cut
    try:
        s.expect_no_lookahead("__cut__", MONTH_END)
    except CheckFailed as exc:
        raise CheckFailed(str(exc).replace("__cut__", "profitability")) from None
    finally:
        s.ns.pop("__cut__", None)


@check("Nothing passed in is changed", category="quality", concept="ds.pandas_rolling",
       feedback="Build new tables; never sort, fill or add columns to the caller's DataFrames in place.")
def no_mutation(s):
    keep = CLOSES.columns[CLOSES.columns % 20 == 0]
    s.expect_no_mutation("profitability", CLOSES[keep].copy(), FILINGS[FILINGS["company_id"].isin(keep)].copy())
    s.expect_no_mutation("volatility", RETURNS[keep].copy())
    s.expect_no_mutation("momentum", MONTH_END[keep].copy())
