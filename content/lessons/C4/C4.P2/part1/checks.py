import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect, short
from pit import book_to_market, market_cap, momentum, monthly_returns, profitability, six_portfolios, volatility
from screening import load, month_ends

COMPANIES, FILINGS, CLOSES, FX = load()
BILLS = pd.read_csv("usd_bills_monthly.csv", parse_dates=["date"])
FIRM = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")
COLUMNS = ["MKT_RF", "SMB", "HML", "MOM", "QUAL", "LOWVOL", "RF"]
PANEL = CLOSES.loc[month_ends(CLOSES)]
_CACHE = {}


def assembled(closes, filings, companies, fx, bills):
    """The library assembled from the reviewed functions on a long table, for deliveries other than the firm's."""
    returns, caps = monthly_returns(closes), market_cap(closes, filings)
    ends = list(caps.index)
    nxt = returns.reindex(ends[1:])
    nxt.index = ends[:-1]
    w = caps.iloc[:-1]
    mkt = ((w * nxt).sum(axis=1, min_count=1) / w.where(nxt.notna()).sum(axis=1))
    mkt.index = ends[1:]
    out = {}
    signals = {"HML": book_to_market(closes, filings, companies, fx), "MOM": momentum(closes.loc[ends]),
               "QUAL": profitability(closes, filings), "LOWVOL": volatility(returns).reindex(ends)}
    for name, sig in signals.items():
        six = six_portfolios(sig, caps, returns)
        spread = (six["SH"] + six["BH"]) / 2 - (six["SL"] + six["BL"]) / 2
        out[name] = -spread if name == "LOWVOL" else spread
        if name == "HML":
            out["SMB"] = (six["SL"] + six["SM"] + six["SH"]) / 3 - (six["BL"] + six["BM"] + six["BH"]) / 3
    y = bills.sort_values("date")["yield_3m"].to_numpy()
    rf = pd.Series(np.r_[np.nan, y[:-1]] / 12, index=pd.DatetimeIndex(bills.sort_values("date")["date"]))
    lib = pd.DataFrame(out)
    lib["RF"] = rf.reindex(lib.index)
    lib["MKT_RF"] = mkt.reindex(lib.index) - lib["RF"]
    start = lib.index[lib[["MKT_RF", "SMB", "HML"]].notna().all(axis=1)][0]
    return lib.loc[start:, COLUMNS]


def library(s, args=None, key="firm", label="closes, filings, companies, fx, bills"):
    if key not in _CACHE:
        got = s.call("factor_library", *(args or (CLOSES, FILINGS, COMPANIES, FX, BILLS)))
        expect.true(isinstance(got, pd.DataFrame), f"`factor_library({label})` should return a DataFrame, but it returned {short(got)}.")
        expect.equal(list(got.columns), COLUMNS, what=f"list(factor_library({label}).columns)")
        _CACHE[key] = got
    return _CACHE[key]


def agree(got, ref, columns, label):
    expect.equal(len(got), len(ref), what=f"len(factor_library({label}))")
    if not got.index.equals(ref.index):
        raise CheckFailed(f"`factor_library({label})` should be indexed by the {len(ref)} month ends from "
                          f"{ref.index[0].date()} to {ref.index[-1].date()}, dated by the month earned.")
    for name in columns:
        a, b = got[name].to_numpy(float), ref[name].to_numpy(float)
        expect.true(np.array_equal(np.isnan(a), np.isnan(b)), f'`factor_library({label})["{name}"]` has values where the '
                    "reference has none, or the reverse: a factor is NaN only in months where it cannot yet be formed.")
        worst = float(np.nanmax(np.abs(a - b)))
        expect.true(worst < 1e-9, f'`factor_library({label})["{name}"]` differs from the reference by up to {worst:.3g}.')


@check("The months and the columns", concept="port.factor_models",
       feedback="One row per month earned, from 31 May 2021 (the first month with SMB, HML and the market) to October "
       "2026, with the seven columns in the order given.")
def months(s):
    got = library(s)
    agree(got, FIRM, [], "...")


@check("Size and value reproduce the firm's file", concept="port.fama_french",
       feedback="SMB is the average of the three small portfolios minus the three big ones from the book-to-market "
       "sort; HML half the two high minus half the two low.")
def size_value(s):
    agree(library(s), FIRM, ["SMB", "HML"], "...")


@check("Momentum, quality and low volatility reproduce the firm's file", concept="port.quality_factor",
       feedback="The same 2x3 sort on each signal: momentum on month-end closes, profitability from the filings, and "
       "volatility reindexed to the month ends of the market caps. LOWVOL is long the low end.")
def styles(s):
    agree(library(s), FIRM, ["MOM", "QUAL", "LOWVOL"], "...")


@check("The risk-free rate and the market", concept="port.factor_models",
       feedback="RF for a month is the yield at the previous month end divided by 12: the bill bought as the month "
       "begins. MKT_RF is the market-cap-weighted return of every company with a market cap at formation, minus RF.")
def market(s):
    agree(library(s), FIRM, ["RF", "MKT_RF"], "...")


@check("No look-ahead", category="correctness", concept="se.reproducibility",
       feedback="A month's factors may use prices, filings and bill yields up to that month end only.")
def lookahead(s):
    player = s.fn("factor_library")

    def cut(panel):
        day = panel.index.max()
        return player(CLOSES[CLOSES.index <= day], FILINGS[FILINGS["published_on"] <= day], COMPANIES,
                      FX[FX.index <= day], BILLS[BILLS["date"] <= day])

    s.ns["__cut__"] = cut
    try:
        s.expect_no_lookahead("__cut__", PANEL)
    except CheckFailed as exc:
        raise CheckFailed(str(exc).replace("__cut__", "factor_library")) from None
    finally:
        s.ns.pop("__cut__", None)


@check("Nothing passed in is changed", category="quality", concept="se.reproducibility",
       feedback="Build new tables; never sort, fill or add columns to the caller's DataFrames.")
def no_mutation(s):
    keep = CLOSES.columns[CLOSES.columns % 10 == 0]
    s.expect_no_mutation("factor_library", CLOSES[keep].copy(), FILINGS[FILINGS["company_id"].isin(keep)].copy(),
                         COMPANIES.copy(), FX.copy(), BILLS.copy())


@check("Hidden check", hidden=True, category="edge", concept="port.long_short_factors",
       feedback="A hidden check runs the library on a delivery with a third of the companies. Every breakpoint, weight "
       "and first month must come from the companies that are there, not from anything fixed for the full database.")
def subset(s):
    keep = CLOSES.columns[CLOSES.columns % 3 == 1]
    args = (CLOSES[keep], FILINGS[FILINGS["company_id"].isin(keep)], COMPANIES, FX, BILLS)
    agree(library(s, args, "subset", "a third of the companies"), assembled(*args), ["SMB", "HML", "MOM", "QUAL", "LOWVOL"], "a third of the companies")


@check("Hidden check", hidden=True, category="correctness", concept="port.factor_models",
       feedback="A hidden check passes a bills file with different yields. RF must come from the bills given, the "
       "previous month end's yield over 12, and MKT_RF must move with it; nothing about the firm's rates may be fixed in code.")
def other_bills(s):
    bills = BILLS.assign(yield_3m=BILLS["yield_3m"] + 0.01 * np.arange(len(BILLS)) / len(BILLS))
    keep = CLOSES.columns[CLOSES.columns % 4 == 0]
    args = (CLOSES[keep], FILINGS[FILINGS["company_id"].isin(keep)], COMPANIES, FX, bills)
    agree(library(s, args, "bills", "a delivery with other bill yields"), assembled(*args), ["RF", "MKT_RF"], "a delivery with other bill yields")
