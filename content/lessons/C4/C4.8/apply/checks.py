import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect, short
from screening import load, month_ends

COMPANIES, FILINGS, CLOSES, FX = load()
ENDS = month_ends(CLOSES)
PANEL = CLOSES.loc[ENDS]


def reference_inputs(closes, filings, companies, fx):
    """Returns by forward-filling, caps and book-to-market by an as-of join on each company's filing frontier."""
    ends = month_ends(closes)
    returns = pd.DataFrame(closes.ffill().loc[ends].iloc[1:].to_numpy() / closes.loc[ends].iloc[:-1].to_numpy() - 1,
                           index=ends[1:], columns=closes.columns)
    f = filings.sort_values(["company_id", "published_on", "filing_id"])
    front = f[f["period_end"] >= f.groupby("company_id")["period_end"].cummax()]
    grid = pd.MultiIndex.from_product([ends, closes.columns], names=["date", "company_id"]).to_frame(index=False)
    q = pd.merge_asof(grid.sort_values("date"), front.sort_values(["published_on", "filing_id"]), left_on="date",
                      right_on="published_on", by="company_id").set_index(["date", "company_id"])
    shares = q["shares_m"].unstack().reindex(index=ends, columns=closes.columns)
    equity = q["total_equity_m"].unstack().reindex(index=ends, columns=closes.columns)
    caps = closes.loc[ends] * shares
    rate = fx.loc[ends, companies["reporting_currency"].reindex(closes.columns)].to_numpy()
    bm = (equity * rate / caps).where(equity > 0)
    return returns, caps, bm


def reference(closes, filings, companies, fx):
    """A long table of (formation date, company, cap, book-to-market, next return), grouped by date."""
    returns, caps, bm = reference_inputs(closes, filings, companies, fx)
    nxt = pd.DataFrame(returns.to_numpy(), index=caps.index[:-1], columns=returns.columns)
    long = pd.DataFrame({"cap": caps.iloc[:-1].stack(), "bm": bm.iloc[:-1].reindex(columns=caps.columns).stack(future_stack=True),
                         "r": nxt.stack(future_stack=True)}).dropna(subset=["cap"])
    long = long.reset_index(names=["date", "company_id"])
    earned = dict(zip(caps.index[:-1], caps.index[1:]))
    rows = {}
    for date, m in long.groupby("date"):
        if m["bm"].notna().sum() == 0:
            continue
        cap, r = m["cap"].to_numpy(), m["r"].to_numpy()
        big = cap > np.median(cap)
        b = m["bm"].to_numpy()
        has = ~np.isnan(b)
        lo, hi = np.quantile(b[has], 0.3), np.quantile(b[has], 0.7)
        level = np.where(~has, "", np.where(b <= lo, "L", np.where(b >= hi, "H", "M")))
        p = {}
        for s_name, s_mask in (("S", ~big), ("B", big)):
            for l_name in "LMH":
                k = s_mask & (level == l_name)
                p[s_name + l_name] = (r[k] * cap[k]).sum() / cap[k].sum()
        rows[earned[date]] = {"MKT": (r * cap).sum() / cap.sum(),
                              "SMB": (p["SL"] + p["SM"] + p["SH"] - p["BL"] - p["BM"] - p["BH"]) / 3,
                              "HML": (p["SH"] + p["BH"] - p["SL"] - p["BL"]) / 2}
    return pd.DataFrame(rows).T


REF = reference(CLOSES, FILINGS, COMPANIES, FX)
_SUB = CLOSES.columns[CLOSES.columns % 3 == 0]
SUB = (CLOSES[_SUB], FILINGS[FILINGS["company_id"].isin(_SUB)], COMPANIES, FX)
REF_SUB = reference(*SUB)
_CACHE = {}


def factors(s, args=(CLOSES, FILINGS, COMPANIES, FX), key="full", label="closes, filings, companies, fx"):
    if key not in _CACHE:
        got = s.call("size_value_factors", *args)
        expect.true(isinstance(got, pd.DataFrame), f"`size_value_factors({label})` should return a DataFrame, but it returned {short(got)}.")
        expect.equal(sorted(got.columns), ["HML", "MKT", "SMB"], what=f"sorted(size_value_factors({label}).columns)")
        _CACHE[key] = got
    return _CACHE[key]


def column(s, name, ref, args=(CLOSES, FILINGS, COMPANIES, FX), key="full", label="..."):
    got = factors(s, args, key, label)
    expect.equal(len(got), len(ref), what=f"len(size_value_factors({label}))")
    for day in ref.index:
        if pd.Timestamp(day) not in got.index:
            raise CheckFailed(f"`size_value_factors({label})` has no row for {day.date()}. Date each row by the month in "
                              "which its returns are earned.")
        expect.close(got.loc[day, name], ref.loc[day, name], tol=1e-9, what=f'size_value_factors({label}).loc[{day.date()}, "{name}"]')


@check("The months: one row per month earned, from 31 May 2021", concept="port.long_short_factors",
       feedback="The first portfolios can be formed on the first month end with any book-to-market values (30 April "
       "2021); they earn May's returns, so the first row is dated 31 May 2021. The last row is October 2026.")
def months(s):
    got = factors(s)
    expect.equal(len(got), len(REF), what="len(size_value_factors(...))")
    expect.equal(pd.Timestamp(got.index[0]), REF.index[0], what="size_value_factors(...).index[0]")
    expect.equal(pd.Timestamp(got.index[-1]), REF.index[-1], what="size_value_factors(...).index[-1]")


@check("MKT: the value-weighted market", concept="port.fama_french",
       feedback="Every company with a market cap at the formation month end, weighted by that market cap, earning the "
       "following month's return (delisting returns included).")
def mkt(s):
    column(s, "MKT", REF)


@check("HML: cheap minus dear, within each size", concept="port.long_short_factors",
       feedback="Value breakpoints are the 30th and 70th percentiles of book-to-market among companies with both a "
       "market cap and a book-to-market, ends included in the outer groups. HML is the average of the two high "
       "portfolios minus the average of the two low ones, each portfolio weighted by market cap at formation.")
def hml(s):
    column(s, "HML", REF)


@check("SMB: small minus big, across the value groups", concept="port.size_value",
       feedback="Small means a market cap at or below the median of every company with one. SMB is the average of the "
       "three small portfolios minus the average of the three big ones, from the same six portfolios as HML.")
def smb(s):
    column(s, "SMB", REF)


@check("Any universe", category="edge", concept="port.long_short_factors",
       feedback="Nothing may assume the full database: on a third of the companies, every breakpoint and weight is "
       "recomputed among the companies that are there.")
def subset(s):
    for name in ("MKT", "SMB", "HML"):
        column(s, name, REF_SUB, args=SUB, key="sub", label="a third of the companies")


@check("No look-ahead", category="correctness", concept="port.long_short_factors",
       feedback="A month's factor returns may use prices and filings up to that month end only.")
def lookahead(s):
    player = s.fn("size_value_factors")

    def cut(panel):
        day = panel.index.max()
        return player(CLOSES[CLOSES.index <= day], FILINGS[FILINGS["published_on"] <= day], COMPANIES, FX[FX.index <= day])

    s.ns["__cut__"] = cut
    try:
        s.expect_no_lookahead("__cut__", PANEL)
    except CheckFailed as exc:
        raise CheckFailed(str(exc).replace("__cut__", "size_value_factors")) from None
    finally:
        s.ns.pop("__cut__", None)


@check("Nothing passed in is changed", category="quality", concept="ds.pandas_groupby",
       feedback="Build new tables; never add columns to the caller's DataFrames or sort them in place.")
def no_mutation(s):
    keep = CLOSES.columns[CLOSES.columns % 10 == 0]
    s.expect_no_mutation("size_value_factors", CLOSES[keep].copy(), FILINGS[FILINGS["company_id"].isin(keep)].copy(),
                         COMPANIES.copy(), FX.copy())
