import sqlite3

import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect, short
from screening import load, month_ends

COMPANIES, FILINGS, CLOSES, FX = load()
ENDS = month_ends(CLOSES)
PANEL = CLOSES.loc[ENDS]          # month-end rows only: the probe dates of the look-ahead checks


def reference_returns(closes):
    """Forward-filled closes on month ends over the previous month end's real close."""
    ends = month_ends(closes)
    carried = closes.ffill().loc[ends]
    real = closes.loc[ends]
    out = carried.iloc[1:].to_numpy() / real.iloc[:-1].to_numpy() - 1
    return pd.DataFrame(out, index=ends[1:], columns=closes.columns)


def reference_quarters(filings, dates):
    """The frontier of each company's filings (a new latest quarter, or a restatement of the current one), then the
    last frontier row published on or before each date: an as-of join, not a loop."""
    f = filings.sort_values(["company_id", "published_on", "filing_id"])
    front = f[f["period_end"] >= f.groupby("company_id")["period_end"].cummax()]
    grid = pd.DataFrame({"date": np.repeat(dates.to_numpy(), FILINGS["company_id"].nunique()),
                         "company_id": np.tile(np.sort(FILINGS["company_id"].unique()), len(dates))})
    out = pd.merge_asof(grid.sort_values("date"), front.sort_values(["published_on", "filing_id"]), left_on="date",
                        right_on="published_on", by="company_id", direction="backward")
    return out.set_index(["date", "company_id"])


def reference_panels(closes, filings, fx):
    q = reference_quarters(filings, month_ends(closes))
    ends = month_ends(closes)
    shares = q["shares_m"].unstack().reindex(index=ends, columns=closes.columns)
    equity = q["total_equity_m"].unstack().reindex(index=ends, columns=closes.columns)
    caps = closes.loc[ends] * shares
    rate = fx.loc[ends, COMPANIES["reporting_currency"].reindex(closes.columns)].to_numpy()
    bm = (equity * rate / caps).where(equity > 0)
    return caps, bm


RETURNS = reference_returns(CLOSES)
CAPS, BM = reference_panels(CLOSES, FILINGS, FX)
DB = sqlite3.connect("screening.db")


def sql_latest(company_id, day):
    """The latest known quarter's figures on `day`, straight from SQL."""
    return DB.execute(
        "SELECT shares_m, total_equity_m FROM filings WHERE company_id = ? AND published_on <= ? "
        "AND period_end = (SELECT MAX(period_end) FROM filings WHERE company_id = ? AND published_on <= ?) "
        "ORDER BY published_on DESC, filing_id DESC LIMIT 1", (company_id, day, company_id, day)).fetchone()


def frame(s, name, *args, label):
    got = s.call(name, *args)
    expect.true(isinstance(got, pd.DataFrame), f"`{name}({label})` should return a DataFrame, but it returned {short(got)}.")
    return got


def value(got, day, company, what):
    try:
        return got.loc[pd.Timestamp(day), company]
    except KeyError:
        raise CheckFailed(f"`{what}` has no row for {day} or no column for company_id {company}. Index by month end "
                          "(the dates `month_ends(closes)` gives) and keep one column per company_id.") from None


def no_lookahead(s, name, *args):
    """s.expect_no_lookahead on the month-end panel, with every input cut at the probe date."""
    player = s.fn(name)

    def cut(panel):
        day = panel.index.max()
        trimmed = []
        for arg in args:
            if isinstance(arg, pd.DataFrame) and "published_on" in arg.columns:
                trimmed.append(arg[arg["published_on"] <= day])
            elif isinstance(arg, pd.DataFrame) and isinstance(arg.index, pd.DatetimeIndex):
                trimmed.append(arg[arg.index <= day])
            else:
                trimmed.append(arg)
        return player(*trimmed)

    s.ns["__cut__"] = cut
    try:
        s.expect_no_lookahead("__cut__", PANEL)
    except CheckFailed as exc:
        raise CheckFailed(str(exc).replace("__cut__", name)) from None
    finally:
        s.ns.pop("__cut__", None)


@check("monthly_returns: one row per month, one column per company", concept="port.long_short_factors",
       feedback="Index by month end from the second month end, keep every company as a column, and divide each "
       "month end's close by the previous month end's.")
def returns_values(s):
    got = frame(s, "monthly_returns", CLOSES, label="closes")
    expect.equal(len(got), len(RETURNS), what="len(monthly_returns(closes))")
    expect.equal(pd.Timestamp(got.index[0]), RETURNS.index[0], what="monthly_returns(closes).index[0]")
    for day, company in (("2023-05-31", 3), ("2025-11-28", 78), ("2026-10-30", 1600)):
        expect.close(value(got, day, company, "monthly_returns(closes)"), RETURNS.loc[day, company], tol=1e-12,
                     what=f"monthly_returns(closes).loc[{day}, {company}]")


@check("Delisting returns: the last close in the month", category="edge", concept="port.long_short_factors",
       feedback="A company that stops trading during a month earns its last close over the previous month end's, and "
       "zero if it last traded on the previous month end. Leaving these months out, or carrying the last price to later "
       "months, removes failures from the record or invents returns that never existed.")
def delisting(s):
    got = frame(s, "monthly_returns", CLOSES, label="closes")
    expect.close(value(got, "2024-01-31", 1259, "monthly_returns(closes)"), 3.25 / 5.12 - 1, tol=1e-12,
                 what="monthly_returns(closes).loc[2024-01-31, 1259] (a company that failed in January 2024)")
    expect.close(value(got, "2025-04-30", 171, "monthly_returns(closes)"), 0.0, tol=1e-12,
                 what="monthly_returns(closes).loc[2025-04-30, 171] (last traded on 31 March 2025)")
    later = value(got, "2025-05-30", 171, "monthly_returns(closes)")
    expect.true(pd.isna(later), f"`monthly_returns(closes).loc[2025-05-30, 171]` should be NaN: the company was no "
                f"longer listed, but it is {short(later)}.")
    listing = value(got, "2022-01-31", 1879, "monthly_returns(closes)")
    expect.true(pd.isna(listing), f"`monthly_returns(closes).loc[2022-01-31, 1879]` should be NaN: the company listed "
                f"on 14 January 2022 and had no close on the previous month end, but it is {short(listing)}.")


@check("market_cap: the latest known quarter's share count", concept="port.factor_models",
       feedback="On each month end take the filings published on or before it, find each company's latest quarter by "
       "period_end, and use that quarter's most recently published version.")
def caps_values(s):
    got = frame(s, "market_cap", CLOSES, FILINGS, label="closes, filings")
    expect.equal(len(got), len(ENDS), what="len(market_cap(closes, filings))")
    for day, company in (("2023-07-31", 24), ("2024-10-31", 3), ("2025-09-30", 47)):
        shares, _ = sql_latest(company, day)
        expect.close(value(got, day, company, "market_cap(closes, filings)"), CLOSES.loc[day, company] * shares, rel=1e-9,
                     what=f"market_cap(closes, filings).loc[{day}, {company}]")


@check("A restatement of an older quarter does not replace a newer one", category="edge", concept="port.factor_models",
       feedback="Radstock Gas's restatement of its first quarter was published after its second quarter. On 31 October "
       "2024 the latest known quarter is still the second. Choose the quarter first (latest period_end among the known "
       "filings) and the version second.")
def old_restatement(s):
    got = frame(s, "market_cap", CLOSES, FILINGS, label="closes, filings")
    expect.close(value(got, "2024-10-31", 3, "market_cap(closes, filings)"), CLOSES.loc["2024-10-31", 3] * 126.932,
                 rel=1e-9, what="market_cap(closes, filings).loc[2024-10-31, 3]")


@check("book_to_market: equity in the reporting currency, converted on the day", concept="port.factor_models",
       feedback="Book equity is in the reporting currency, which is not always the listing currency: convert it with "
       "the month end's rate for `reporting_currency`. Equity at or below zero gives NaN.")
def bm_values(s):
    got = frame(s, "book_to_market", CLOSES, FILINGS, COMPANIES, FX, label="closes, filings, companies, fx")
    for day, company in (("2024-11-29", 78), ("2025-09-30", 47), ("2025-10-31", 47), ("2026-06-30", 1879)):
        shares, equity = sql_latest(company, day)
        rate = FX.loc[day, COMPANIES.loc[company, "reporting_currency"]]
        expect.close(value(got, day, company, "book_to_market(...)"), equity * rate / (CLOSES.loc[day, company] * shares),
                     rel=1e-9, what=f"book_to_market(...).loc[{day}, {company}]")
    negative = value(got, "2024-02-29", 103, "book_to_market(...)")
    expect.true(pd.isna(negative), f"`book_to_market(...).loc[2024-02-29, 103]` should be NaN (negative book equity), "
                f"but it is {short(negative)}.")


@check("Every month end, every company", category="numerical", concept="port.factor_models",
       feedback="Beyond the spot checks, the whole table is compared with an independent as-of join. Look for companies "
       "whose first filings arrive with their listing, quarters filed out of order, and missing figures.")
def full_panels(s):
    got = frame(s, "book_to_market", CLOSES, FILINGS, COMPANIES, FX, label="closes, filings, companies, fx")
    got = got.reindex(index=BM.index, columns=BM.columns)
    expect.equal(int(got.notna().sum().sum()), int(BM.notna().sum().sum()), what="the number of defined book-to-market values")
    worst = float(np.nanmax(np.abs(got.to_numpy() - BM.to_numpy())))
    expect.true(worst < 1e-9, f"`book_to_market(...)` differs from the reference by up to {worst:.3g} somewhere in the table.")


@check("No look-ahead in returns", category="correctness", concept="port.long_short_factors",
       feedback="The return for a month may use closes up to that month end only.")
def returns_lookahead(s):
    no_lookahead(s, "monthly_returns", CLOSES)


@check("No look-ahead in book-to-market", category="correctness", concept="port.long_short_factors",
       feedback="Each month end's value must be what the firm knew that day: filings published on or before it, in the "
       "versions published by then. Joining on period_end, or using each quarter's final restated figures, uses "
       "information that arrived later.")
def bm_lookahead(s):
    no_lookahead(s, "book_to_market", CLOSES, FILINGS, COMPANIES, FX)


@check("Nothing passed in is changed", category="quality", concept="ds.pandas_sorting",
       feedback="Sort and filter into new tables; never sort the caller's filings in place or add columns to them.")
def no_mutation(s):
    small = CLOSES.iloc[:, :40]
    s.expect_no_mutation("book_to_market", small.copy(), FILINGS[FILINGS["company_id"] <= 40].copy(), COMPANIES.copy(), FX.copy())
