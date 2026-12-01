import csv
import math

import numpy as np
import pandas as pd
from qcheck import CheckFailed, check, expect, short

COLUMNS = ["market_cap_m", "pe", "earnings_yield", "pb", "roe", "net_debt_m", "ev_m", "ev_ebitda"]
NAN = float("nan")


# ---- an independent reference: the csv module and plain arithmetic ------------------------------------


def rows(name):
    with open(name, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def latest_close():
    latest = {}
    for row in rows("prices.csv"):
        if row["ticker"] not in latest or row["date"] > latest[row["ticker"]][0]:
            latest[row["ticker"]] = (row["date"], float(row["close"]))
    return {ticker: value for ticker, (_, value) in latest.items()}


def missing(x):
    return x is None or (isinstance(x, float) and math.isnan(x))


def positive_ratio(top, bottom):
    if missing(top) or missing(bottom) or bottom <= 0:
        return NAN
    return top / bottom


def reference(fiscal_year=2025):
    securities = rows("securities.csv")
    income = {r["ticker"]: r for r in rows("income_statement.csv") if int(r["fiscal_year"]) == fiscal_year}
    balance = {r["ticker"]: r for r in rows("balance_sheet.csv") if int(r["fiscal_year"]) == fiscal_year}
    close = latest_close()
    out = {}
    for sec in securities:
        t = sec["ticker"]
        i, b = income[t], balance[t]
        mcap = close[t] * float(b["shares_year_end_m"])
        ni, eq, ebitda = float(i["net_income_m"]), float(b["total_equity_m"]), float(i["ebitda_m"])
        nd = float(b["short_term_debt_m"]) + float(b["long_term_debt_m"]) - float(b["cash_m"])
        ev = mcap + nd
        out[t] = {
            "market_cap_m": mcap,
            "pe": positive_ratio(mcap, ni),
            "earnings_yield": ni / mcap,
            "pb": positive_ratio(mcap, eq),
            "roe": positive_ratio(ni, eq),
            "net_debt_m": nd,
            "ev_m": ev,
            "ev_ebitda": NAN if sec["sector"] == "Financials" else positive_ratio(ev, ebitda),
        }
    return out


# ---- helpers -----------------------------------------------------------------------------------------


def load():
    income = pd.read_csv("income_statement.csv")
    balance = pd.read_csv("balance_sheet.csv")
    securities = pd.read_csv("securities.csv")
    prices = pd.read_csv("prices.csv")
    close = prices.sort_values("date").groupby("ticker")["close"].last()
    return income, balance, securities, close


def table_of(s, *args, what="multiples(income, balance, securities, close)", **kwargs):
    table = s.call("multiples", *args, **kwargs)
    expect.true(
        isinstance(table, pd.DataFrame),
        f"`{what}` should return a DataFrame, but it returned {short(table)} ({type(table).__name__}).",
    )
    expect.true(
        table.index.name == "ticker",
        f"The index of `{what}` should be the tickers, named `ticker`; its name is {table.index.name!r}.",
    )
    expect.true(
        list(table.columns) == COLUMNS,
        f"`{what}` should have exactly these columns, in this order: {COLUMNS}. It has {list(table.columns)}.",
    )
    return table


def cell(table, ticker, column, what):
    try:
        return float(table.loc[ticker, column])
    except KeyError:
        raise CheckFailed(f"`{what}` has no row for {ticker!r}.") from None
    except (TypeError, ValueError):
        raise CheckFailed(f"`{what}.loc[{ticker!r}, {column!r}]` should be a number.") from None


def compare(table, expected, columns, what, tickers=None, rel=1e-9):
    for ticker in tickers or sorted(expected):
        for column in columns:
            want = expected[ticker][column]
            got = cell(table, ticker, column, what)
            label = f"{what}.loc[{ticker!r}, {column!r}]"
            if missing(want):
                expect.true(math.isnan(got), f"`{label}` should be NaN (undefined), but it is {got!r}.")
            else:
                expect.close(got, want, tol=1e-9, rel=rel, what=label)


# ---- checks ------------------------------------------------------------------------------------------


@check("One row per security, indexed by sorted ticker, eight float columns", concept="val.pe",
       feedback="Build the rows from `securities` (sorted tickers, index named `ticker`) and give the columns "
       "in the order of the brief. Every column holds floats, with NaN where a value is undefined.")
def shape(s):
    table = table_of(s, *load())
    expected = sorted(pd.read_csv("securities.csv")["ticker"])
    expect.true(list(table.index) == expected,
                f"The rows should be the {len(expected)} tickers of `securities`, sorted; they are {short(list(table.index))}.")
    for column in COLUMNS:
        expect.true(table[column].dtype == np.float64,
                    f"Column `{column}` should hold floats (float64); it is {table[column].dtype}.")


@check("Market cap is the close times the year-end shares of that fiscal year", concept="fin.equity",
       feedback="Market capitalisation is the price of the equity: price per share times shares in issue. Use "
       "`shares_year_end_m` from the balance sheet of `fiscal_year`, not the weighted average behind EPS.")
def market_cap(s):
    compare(table_of(s, *load()), reference(), ["market_cap_m"], "table")


@check("P/E and earnings yield for every company", concept="val.pe",
       feedback="P/E is market cap over net income, defined only for a profit. Earnings yield is the reciprocal, "
       "net income over market cap, and it stays defined for a loss: a negative yield.")
def pe_and_yield(s):
    compare(table_of(s, *load()), reference(), ["pe", "earnings_yield"], "table")


@check("A loss-maker has no P/E, and a negative earnings yield", category="edge", concept="val.multiple_pitfalls",
       feedback="A negative P/E is not a low price; it means there were no earnings. Leave `pe` as NaN when net "
       "income is zero or negative, and let the earnings yield carry the sign.")
def loss_makers(s):
    table = table_of(s, *load())
    for ticker in ["TRS", "SBT", "HXR"]:
        pe = cell(table, ticker, "pe", "table")
        expect.true(math.isnan(pe), f"`table.loc[{ticker!r}, 'pe']` should be NaN: {ticker} made a loss in FY2025. It is {pe!r}.")
        ey = cell(table, ticker, "earnings_yield", "table")
        expect.true(ey < 0, f"`table.loc[{ticker!r}, 'earnings_yield']` should be negative for a loss; it is {ey!r}.")


@check("Net debt takes off the cash, so a net-cash company's EV is below its market cap", concept="fin.net_debt",
       feedback="Net debt is short-term plus long-term debt minus cash. A buyer of the whole business takes on the "
       "debt and receives the cash, so EV is market cap plus net debt, which can be negative.")
def net_debt_and_ev(s):
    table = table_of(s, *load())
    compare(table, reference(), ["net_debt_m", "ev_m"], "table")
    for ticker in ["CSM", "VRC"]:
        expect.true(cell(table, ticker, "ev_m", "table") < cell(table, ticker, "market_cap_m", "table"),
                    f"{ticker} holds more cash than debt, so its EV should be below its market cap.")


@check("EV/EBITDA: undefined for Financials and for negative EBITDA", concept="val.ev_ebitda",
       feedback="EV/EBITDA needs positive EBITDA, and means nothing for banks and insurers, whose debt and "
       "deposits are the business itself. Every other company's value is EV over EBITDA.")
def ev_ebitda(s):
    table = table_of(s, *load())
    compare(table, reference(), ["ev_ebitda"], "table")


@check("P/B and ROE, and P/B = P/E x ROE wherever all three are defined", concept="val.pb",
       feedback="P/B is market cap over total equity and ROE is net income over the same year-end equity, both "
       "defined only for positive equity. With matching years and share counts, P/E x ROE reproduces P/B exactly.")
def pb_roe(s):
    table = table_of(s, *load())
    compare(table, reference(), ["pb", "roe"], "table")
    both = table.dropna(subset=["pe", "pb", "roe"])
    gap = (both["pb"] - both["pe"] * both["roe"]).abs().max()
    expect.true(len(both) > 40 and gap < 1e-9, f"P/E x ROE should reproduce P/B for every company; the largest gap is {gap!r}.")


@check("Another fiscal year uses that year's statements and shares", concept="val.pe",
       feedback="`fiscal_year` chooses the statements and the share count; only the close stays the latest one.")
def other_year(s):
    table = table_of(s, *load(), fiscal_year=2024, what="multiples(income, balance, securities, close, fiscal_year=2024)")
    compare(table, reference(2024), COLUMNS, "table_2024", tickers=["TRS", "GRB", "ELB", "AMM"])


@check("Missing figures and non-positive equity give NaN, never an error or an infinity", category="edge",
       concept="ds.missing_data",
       feedback="Reindex onto the securities so that a company without statements for the year, or without a "
       "close, keeps its row with NaN. A zero or negative denominator makes the ratio undefined, not infinite.")
def missing_and_negative(s):
    securities = pd.DataFrame({"ticker": ["ZED", "AAA", "MMM", "QQQ"],
                               "name": ["Zed", "Aaa", "Mmm", "Qqq"],
                               "sector": ["Industrials", "Financials", "Industrials", "Industrials"],
                               "currency": ["USD"] * 4, "listed": ["2001-01-01"] * 4, "beta": [1.0] * 4})
    income = pd.DataFrame({"ticker": ["ZED", "AAA", "MMM"], "fiscal_year": [2025, 2025, 2025],
                           "net_income_m": [0.0, 12.0, 10.0], "ebitda_m": [0.0, 30.0, 40.0]})
    balance = pd.DataFrame({"ticker": ["ZED", "AAA", "MMM"], "fiscal_year": [2025, 2025, 2025],
                            "shares_year_end_m": [10.0, 5.0, 20.0], "total_equity_m": [50.0, 100.0, -25.0],
                            "cash_m": [5.0, 10.0, 0.0], "short_term_debt_m": [1.0, 2.0, 3.0],
                            "long_term_debt_m": [4.0, 8.0, 60.0]})
    close = pd.Series({"ZED": 6.0, "AAA": 20.0, "MMM": 5.0})
    table = table_of(s, income, balance, securities, close, what="multiples(...) on a small invented universe")
    values = table.to_numpy(dtype=float)
    expect.true(not np.isinf(values).any(), "No cell may be infinite: a zero denominator makes a ratio undefined (NaN).")
    expect.true(list(table.index) == ["AAA", "MMM", "QQQ", "ZED"], f"Every security keeps one row, sorted; the rows are {list(table.index)}.")
    expect.true(table.loc["QQQ"].isna().all(), "QQQ has no statements and no close, so every value in its row should be NaN.")
    expect.true(math.isnan(table.loc["ZED", "pe"]) and math.isnan(table.loc["ZED", "ev_ebitda"]),
                "ZED earned exactly zero and had zero EBITDA: its P/E and EV/EBITDA are undefined, not infinite.")
    expect.close(table.loc["ZED", "earnings_yield"], 0.0, tol=1e-12, what="table.loc['ZED', 'earnings_yield']")
    expect.true(math.isnan(table.loc["MMM", "pb"]) and math.isnan(table.loc["MMM", "roe"]),
                "MMM has negative equity, so its P/B and ROE are undefined.")
    expect.close(table.loc["MMM", "pe"], 10.0, tol=1e-12, what="table.loc['MMM', 'pe']")
    expect.close(table.loc["MMM", "ev_ebitda"], (100.0 + 63.0) / 40.0, tol=1e-12, what="table.loc['MMM', 'ev_ebitda']")
    expect.true(math.isnan(table.loc["AAA", "ev_ebitda"]), "AAA is in Financials, so its EV/EBITDA is undefined.")


@check("The inputs are not changed", category="quality", concept="ds.missing_data",
       feedback="Work on filtered or reindexed copies. Adding a column to `income`, or setting its index in place, "
       "changes the caller's data.")
def no_mutation(s):
    s.expect_no_mutation("multiples", *load())
