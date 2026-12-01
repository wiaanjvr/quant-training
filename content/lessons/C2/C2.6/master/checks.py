import csv
import math
import statistics

import numpy as np
import pandas as pd
from qcheck import CheckFailed, check, expect, short

COLUMNS = ["sector", "basis", "multiple", "sector_median", "premium"]
BOOK = {"Financials", "Real Estate"}
NAN = float("nan")


# ---- an independent reference: plain Python over the rows ---------------------------------------------


def nan(x):
    return x is None or (isinstance(x, float) and math.isnan(x))


def positive_ratio(top, bottom):
    if nan(top) or nan(bottom) or bottom <= 0:
        return NAN
    return top / bottom


def reference(securities, income, balance, close, fiscal_year=2025):
    """securities: list of (ticker, sector); income/balance: lists of dicts; close: dict."""
    inc = {r["ticker"]: r for r in income if int(r["fiscal_year"]) == fiscal_year}
    bal = {r["ticker"]: r for r in balance if int(r["fiscal_year"]) == fiscal_year}
    out = {}
    for ticker, sector in securities:
        i, b, price = inc.get(ticker), bal.get(ticker), close.get(ticker, NAN)
        multiple = NAN
        if i is not None and b is not None and not nan(price):
            mcap = price * float(b["shares_year_end_m"])
            if sector in BOOK:
                multiple = positive_ratio(mcap, float(b["total_equity_m"]))
            else:
                ev = mcap + float(b["short_term_debt_m"]) + float(b["long_term_debt_m"]) - float(b["cash_m"])
                multiple = positive_ratio(ev, float(i["ebitda_m"]))
        out[ticker] = {"sector": sector, "basis": "pb" if sector in BOOK else "ev_ebitda", "multiple": multiple}
    for ticker, row in out.items():
        peers = [r["multiple"] for r in out.values() if r["sector"] == row["sector"] and not nan(r["multiple"])]
        row["sector_median"] = statistics.median(peers) if peers else NAN
        row["premium"] = NAN if nan(row["multiple"]) or nan(row["sector_median"]) else row["multiple"] / row["sector_median"] - 1
    return out


def file_rows(name):
    with open(name, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def real_reference(fiscal_year=2025):
    latest = {}
    for row in file_rows("prices.csv"):
        if row["ticker"] not in latest or row["date"] > latest[row["ticker"]][0]:
            latest[row["ticker"]] = (row["date"], float(row["close"]))
    close = {t: v for t, (_, v) in latest.items()}
    securities = [(r["ticker"], r["sector"]) for r in file_rows("securities.csv")]
    return reference(securities, file_rows("income_statement.csv"), file_rows("balance_sheet.csv"), close, fiscal_year)


def load():
    income = pd.read_csv("income_statement.csv")
    balance = pd.read_csv("balance_sheet.csv")
    securities = pd.read_csv("securities.csv")
    prices = pd.read_csv("prices.csv")
    close = prices.sort_values("date").groupby("ticker")["close"].last()
    return income, balance, securities, close


def table_of(s, *args, what="relative_value(income, balance, securities, close)", **kwargs):
    table = s.call("relative_value", *args, **kwargs)
    expect.true(isinstance(table, pd.DataFrame),
                f"`{what}` should return a DataFrame, but it returned {short(table)} ({type(table).__name__}).")
    expect.true(table.index.name == "ticker", f"The index of `{what}` should be named `ticker`; it is {table.index.name!r}.")
    expect.true(list(table.columns) == COLUMNS,
                f"`{what}` should have exactly the columns {COLUMNS}, in that order; it has {list(table.columns)}.")
    return table


def compare(table, expected, what, columns=COLUMNS):
    expect.true(list(table.index) == sorted(expected),
                f"`{what}` should have one row per security, sorted by ticker; its index is {short(list(table.index))}.")
    for t in sorted(expected):
        for c in columns:
            want, got = expected[t][c], table.loc[t, c]
            label = f"{what}.loc[{t!r}, {c!r}]"
            if isinstance(want, str):
                expect.true(got == want, f"`{label}` should be {want!r}; it is {got!r}.")
                continue
            try:
                got = float(got)
            except (TypeError, ValueError):
                raise CheckFailed(f"`{label}` should be a number; it is {short(got)}.") from None
            if math.isnan(want):
                expect.true(math.isnan(got), f"`{label}` should be NaN (undefined); it is {got!r}.")
            else:
                expect.close(got, want, tol=1e-9, rel=1e-9, what=label)


def small_universe(rows):
    """rows: (ticker, sector, close, shares, equity, cash, short, long, ebitda)."""
    securities = pd.DataFrame({"ticker": [r[0] for r in rows], "name": [r[0].title() for r in rows],
                               "sector": [r[1] for r in rows], "currency": "USD", "listed": "2001-01-01", "beta": 1.0})
    with_statements = [r for r in rows if r[3] is not None]
    balance = pd.DataFrame({"ticker": [r[0] for r in with_statements], "fiscal_year": 2025,
                            "shares_year_end_m": [r[3] for r in with_statements],
                            "total_equity_m": [r[4] for r in with_statements], "cash_m": [r[5] for r in with_statements],
                            "short_term_debt_m": [r[6] for r in with_statements], "long_term_debt_m": [r[7] for r in with_statements]})
    income = pd.DataFrame({"ticker": [r[0] for r in with_statements], "fiscal_year": 2025,
                           "ebitda_m": [r[8] for r in with_statements], "net_income_m": 1.0})
    close = pd.Series({r[0]: r[2] for r in rows if r[2] is not None}, dtype=float)
    expected = reference([(r[0], r[1]) for r in rows], income.to_dict("records"), balance.to_dict("records"),
                         close.to_dict())
    return (income, balance, securities, close), expected


# ---- checks ------------------------------------------------------------------------------------------


@check("One row per security with the five columns, and the right basis for each sector", concept="val.pb",
       feedback="Banks, insurers and property companies are valued on book value: their assets are financial "
       "or revalued property. Every other sector is valued on EV/EBITDA, which is neutral to how it is financed.")
def basis(s):
    compare(table_of(s, *load()), real_reference(), "table", columns=["sector", "basis"])


@check("Each company's multiple, with net debt in its enterprise value", concept="val.ev_ebitda",
       feedback="EV is market cap plus short-term and long-term debt minus cash. P/B is market cap over total "
       "equity. Both need a positive denominator; otherwise the multiple is NaN.")
def multiple(s):
    compare(table_of(s, *load()), real_reference(), "table", columns=["multiple"])


@check("Sector medians are medians of the defined multiples", concept="val.multiple_pitfalls",
       feedback="The benchmark is the median of the sector's defined multiples. A mean lets one extreme company "
       "drag the benchmark, and counting an undefined multiple as zero drags it the other way.")
def medians(s):
    table = table_of(s, *load())
    compare(table, real_reference(), "table", columns=["sector_median"])


@check("Premium to the sector median for every company", concept="val.multiple_pitfalls",
       feedback="The premium is the multiple divided by the sector median, minus one: 0.25 is a quarter dearer "
       "than the typical peer, -0.25 a quarter cheaper.")
def premiums(s):
    compare(table_of(s, *load()), real_reference(), "table", columns=["premium"])


@check("Negative EBITDA: no multiple and no premium, but the sector keeps its median", category="edge",
       concept="ds.missing_data",
       feedback="A company without a defined multiple cannot be cheap or dear against its peers, but its peers "
       "still have a median.")
def undefined_rows(s):
    table = table_of(s, *load())
    for t in ["ELB", "HLD"]:
        expect.true(math.isnan(float(table.loc[t, "multiple"])) and math.isnan(float(table.loc[t, "premium"])),
                    f"{t} has negative EBITDA, so its `multiple` and `premium` should be NaN.")
        expect.true(not math.isnan(float(table.loc[t, "sector_median"])), f"{t}'s sector still has a median; it should not be NaN.")


@check("The inputs are not changed", category="quality", concept="ds.missing_data",
       feedback="Work on filtered and reindexed copies; never add columns to the caller's DataFrames.")
def no_mutation(s):
    s.expect_no_mutation("relative_value", *load())


@check("Hidden check", hidden=True, category="edge", concept="val.multiple_pitfalls",
       feedback="A hidden universe has a sector in which no company has a defined multiple, a sector with an even "
       "number of defined values, companies with negative equity or EBITDA, and companies with no statements "
       "or no price. Undefined multiples are left out of the median, never counted as zero, and nothing is "
       "infinite.")
def awkward_sectors(s):
    args, expected = small_universe([
        ("AAA", "Real Estate", 10.0, 10.0, 200.0, 5.0, 10.0, 90.0, 20.0),
        ("BBB", "Real Estate", 4.0, 10.0, 50.0, 1.0, 1.0, 1.0, 5.0),
        ("CCC", "Real Estate", 8.0, 10.0, -20.0, 1.0, 1.0, 1.0, 5.0),
        ("DDD", "Real Estate", 6.0, 10.0, 100.0, 1.0, 1.0, 1.0, 5.0),
        ("EEE", "Real Estate", 3.0, 10.0, 40.0, 1.0, 1.0, 1.0, 5.0),
        ("FFF", "Energy", 5.0, 10.0, 30.0, 2.0, 3.0, 4.0, -10.0),
        ("GGG", "Energy", 5.0, 10.0, 30.0, 2.0, 3.0, 4.0, 0.0),
        ("HHH", "Industrials", 2.0, 50.0, 60.0, 30.0, 5.0, 45.0, 12.0),
        ("III", "Industrials", None, 50.0, 60.0, 30.0, 5.0, 45.0, 12.0),
        ("JJJ", "Industrials", 9.0, None, None, None, None, None, None),
    ])
    table = table_of(s, *args, what="relative_value(...) on a small invented universe")
    numbers = table[["multiple", "sector_median", "premium"]].to_numpy(dtype=float)
    expect.true(not np.isinf(numbers).any(), "No value may be infinite.")
    compare(table, expected, "table")


@check("Hidden check", hidden=True, category="correctness", concept="val.ev_ebitda",
       feedback="A hidden universe separates enterprise value with net debt from one with gross debt, and checks "
       "that a financial company is judged on book value even when its EBITDA is positive.")
def net_debt_and_template(s):
    args, expected = small_universe([
        ("CASHY", "Technology", 20.0, 10.0, 80.0, 150.0, 0.0, 10.0, 10.0),
        ("DEBTY", "Technology", 20.0, 10.0, 80.0, 0.0, 30.0, 120.0, 30.0),
        ("PLAIN", "Technology", 20.0, 10.0, 80.0, 20.0, 10.0, 10.0, 25.0),
        ("BANKA", "Financials", 15.0, 10.0, 300.0, 50.0, 400.0, 900.0, 80.0),
        ("BANKB", "Financials", 15.0, 10.0, 100.0, 50.0, 400.0, 900.0, -5.0),
    ])
    table = table_of(s, *args, what="relative_value(...) on a small invented universe")
    compare(table, expected, "table")


@check("Hidden check", hidden=True, category="correctness", concept="val.pe",
       feedback="A hidden case uses another fiscal year: the statements and the year-end share count both come "
       "from that year; only the close stays the latest.")
def other_year(s):
    table = table_of(s, *load(), fiscal_year=2024, what="relative_value(..., fiscal_year=2024)")
    compare(table, real_reference(2024), "table")
