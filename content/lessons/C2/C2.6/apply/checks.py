import csv
import math

import numpy as np
import pandas as pd
from qcheck import CheckFailed, check, expect, short

COLUMNS = ["pe", "earnings_yield", "normalised_pe", "normalised_earnings_yield"]
MATERIALS = ["AMM", "BSA", "CPM", "GWC", "KMP", "TRS"]
NAN = float("nan")


# ---- an independent reference from the raw files ------------------------------------------------------


def rows(name):
    with open(name, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def latest_close():
    latest = {}
    for row in rows("prices.csv"):
        if row["ticker"] not in latest or row["date"] > latest[row["ticker"]][0]:
            latest[row["ticker"]] = (row["date"], float(row["close"]))
    return {ticker: value for ticker, (_, value) in latest.items()}


def positive_ratio(top, bottom):
    if top is None or bottom is None or math.isnan(top) or math.isnan(bottom) or bottom <= 0:
        return NAN
    return top / bottom


def reference(tickers, fiscal_year=2025, years=5):
    earnings = {}
    for r in rows("income_statement.csv"):
        earnings.setdefault(r["ticker"], {})[int(r["fiscal_year"])] = float(r["net_income_m"])
    shares = {r["ticker"]: float(r["shares_year_end_m"]) for r in rows("balance_sheet.csv") if int(r["fiscal_year"]) == fiscal_year}
    close = latest_close()
    out = {}
    for t in tickers:
        mcap = close[t] * shares[t]
        window = [earnings[t].get(y) for y in range(fiscal_year - years + 1, fiscal_year + 1)]
        normal = NAN if any(v is None for v in window) else sum(window) / years
        ni = earnings[t][fiscal_year]
        out[t] = {
            "pe": positive_ratio(mcap, ni),
            "earnings_yield": ni / mcap,
            "normalised_pe": positive_ratio(mcap, normal),
            "normalised_earnings_yield": NAN if math.isnan(normal) else normal / mcap,
        }
    return out


def load(tickers=None):
    income = pd.read_csv("income_statement.csv")
    balance = pd.read_csv("balance_sheet.csv")
    prices = pd.read_csv("prices.csv")
    close = prices.sort_values("date").groupby("ticker")["close"].last()
    if tickers is not None:
        close = close[close.index.isin(tickers)]
    return income, balance, close


def table_of(s, *args, what="normalised_multiples(income, balance, close)", **kwargs):
    table = s.call("normalised_multiples", *args, **kwargs)
    expect.true(isinstance(table, pd.DataFrame),
                f"`{what}` should return a DataFrame, but it returned {short(table)} ({type(table).__name__}).")
    expect.true(table.index.name == "ticker", f"The index of `{what}` should be named `ticker`; it is {table.index.name!r}.")
    expect.true(list(table.columns) == COLUMNS,
                f"`{what}` should have exactly the columns {COLUMNS}, in that order; it has {list(table.columns)}.")
    return table


def compare(table, expected, what, columns=COLUMNS):
    expect.true(list(table.index) == sorted(expected),
                f"`{what}` should have one row per ticker in `close`, sorted: {short(sorted(expected))}. It has {short(list(table.index))}.")
    for t in sorted(expected):
        for c in columns:
            want, got = expected[t][c], float(table.loc[t, c])
            label = f"{what}.loc[{t!r}, {c!r}]"
            if math.isnan(want):
                expect.true(math.isnan(got), f"`{label}` should be NaN (undefined), but it is {got!r}.")
            else:
                expect.close(got, want, tol=1e-9, rel=1e-9, what=label)


def ranking(s, table, column, what):
    result = s.call("cheapest_first", table, column)
    try:
        result = list(result)
    except TypeError:
        raise CheckFailed(f"`{what}` should return a list of tickers, but it returned {short(result)}.") from None
    return [str(t) for t in result]


# ---- checks ------------------------------------------------------------------------------------------


@check("Trailing P/E and earnings yield for every company", concept="val.pe",
       feedback="Market cap is the latest close times the year-end shares of `fiscal_year`. P/E needs a profit; "
       "earnings yield is defined for a loss.")
def trailing(s):
    table = table_of(s, *load())
    compare(table, reference(sorted(load()[2].index)), "table", columns=["pe", "earnings_yield"])


@check("Normalised figures average five years of net income", concept="val.multiple_pitfalls",
       feedback="Normalised earnings are the mean net income over the `years` fiscal years ending with "
       "`fiscal_year`, here FY2021 to FY2025, and the multiples use them in place of one year's profit.")
def normalised(s):
    table = table_of(s, *load())
    compare(table, reference(sorted(load()[2].index)), "table")


@check("Tarn Steel: no trailing P/E, a normalised P/E of about 10.7", concept="val.multiple_pitfalls",
       feedback="Tarn Steel lost money in FY2025, so its trailing P/E is undefined, but its five-year average "
       "net income is positive, so its normalised P/E is defined.")
def tarn_steel(s):
    table = table_of(s, *load(MATERIALS), what="normalised_multiples(income, balance, materials_close)")
    expect.true(math.isnan(float(table.loc["TRS", "pe"])), "Tarn Steel's trailing `pe` should be NaN: it made a loss.")
    expect.close(float(table.loc["TRS", "normalised_pe"]), reference(["TRS"])["TRS"]["normalised_pe"], rel=1e-9,
                 what="table.loc['TRS', 'normalised_pe']")


@check("A shorter window, and an average that is a loss", category="edge", concept="val.multiple_pitfalls",
       feedback="Use the `years` you are given. When the average of the window is a loss, the normalised P/E is "
       "undefined but the normalised earnings yield is a negative number.")
def three_years(s):
    table = table_of(s, *load(MATERIALS), years=3, what="normalised_multiples(income, balance, materials_close, years=3)")
    compare(table, reference(MATERIALS, years=3), "table_3y")


@check("Another fiscal year moves the window and the share count", concept="val.pe",
       feedback="`fiscal_year` sets the last year of the window, the year of the trailing earnings, and the "
       "year-end share count used for market cap.")
def other_year(s):
    table = table_of(s, *load(MATERIALS), fiscal_year=2024, years=3,
                     what="normalised_multiples(income, balance, materials_close, fiscal_year=2024, years=3)")
    compare(table, reference(MATERIALS, fiscal_year=2024, years=3), "table_2024")


@check("A company missing a year of the window has no normalised figures", category="edge", concept="ds.missing_data",
       feedback="Count the years each company has in the window. An average of fewer years than asked for is not "
       "the average the column claims to be, so leave it undefined. Trailing figures need only the one year.")
def missing_year(s):
    income = pd.DataFrame({"ticker": ["NEW", "NEW", "OLD", "OLD", "OLD"], "fiscal_year": [2024, 2025, 2023, 2024, 2025],
                           "net_income_m": [40.0, 60.0, 10.0, 20.0, 30.0]})
    balance = pd.DataFrame({"ticker": ["NEW", "OLD"], "fiscal_year": [2025, 2025], "shares_year_end_m": [10.0, 10.0]})
    close = pd.Series({"OLD": 6.0, "NEW": 12.0})
    table = table_of(s, income, balance, close, years=3, what="normalised_multiples(...) with a recent listing")
    expect.true(list(table.index) == ["NEW", "OLD"], f"The rows should be ['NEW', 'OLD']; they are {list(table.index)}.")
    expect.true(math.isnan(float(table.loc["NEW", "normalised_pe"])) and math.isnan(float(table.loc["NEW", "normalised_earnings_yield"])),
                "NEW has only two of the three years, so both normalised figures should be NaN.")
    expect.close(float(table.loc["NEW", "pe"]), 2.0, tol=1e-12, what="table.loc['NEW', 'pe']")
    expect.close(float(table.loc["OLD", "normalised_pe"]), 3.0, tol=1e-12, what="table.loc['OLD', 'normalised_pe']")


@check("cheapest_first: yields high to low, the loss-maker last", concept="val.multiple_pitfalls",
       feedback="For a yield, more earnings per unit of price is cheaper, so the order is descending, and a "
       "negative yield sorts to the bottom where it belongs.")
def rank_yields(s):
    table = table_of(s, *load(MATERIALS), what="normalised_multiples(income, balance, materials_close)")
    ref = reference(MATERIALS)
    for column in ["earnings_yield", "normalised_earnings_yield"]:
        want = sorted(MATERIALS, key=lambda t: (-ref[t][column], t))
        got = ranking(s, table, column, f"cheapest_first(table, {column!r})")
        expect.true(got == want, f"`cheapest_first(table, {column!r})` should be {want}; it is {got}.")


@check("cheapest_first: P/Es low to high, undefined last, ties by ticker", category="edge", concept="ds.pandas_sorting",
       feedback="For a P/E, lower is cheaper. A NaN must go last however the column is sorted, and two equal "
       "values are ordered by ticker so that the list is the same every time.")
def rank_pe(s):
    table = pd.DataFrame({"pe": [12.0, np.nan, 8.0, 12.0, np.nan], "earnings_yield": [1 / 12, -0.05, 0.125, 1 / 12, np.nan],
                          "normalised_pe": [10.0, 9.0, np.nan, 11.0, 7.0],
                          "normalised_earnings_yield": [0.1, 1 / 9, -0.01, 1 / 11, 1 / 7]},
                         index=pd.Index(["KMP", "ZZZ", "GWC", "AMM", "TRS"], name="ticker"))
    got = ranking(s, table, "pe", "cheapest_first(table, 'pe')")
    expect.true(got == ["GWC", "AMM", "KMP", "TRS", "ZZZ"],
                f"`cheapest_first(table, 'pe')` should be ['GWC', 'AMM', 'KMP', 'TRS', 'ZZZ']; it is {got}.")
    got = ranking(s, table, "earnings_yield", "cheapest_first(table, 'earnings_yield')")
    expect.true(got == ["GWC", "AMM", "KMP", "ZZZ", "TRS"],
                f"`cheapest_first(table, 'earnings_yield')` should be ['GWC', 'AMM', 'KMP', 'ZZZ', 'TRS']; it is {got}.")
    got = ranking(s, table, "normalised_pe", "cheapest_first(table, 'normalised_pe')")
    expect.true(got == ["TRS", "ZZZ", "KMP", "AMM", "GWC"],
                f"`cheapest_first(table, 'normalised_pe')` should be ['TRS', 'ZZZ', 'KMP', 'AMM', 'GWC']; it is {got}.")


@check("cheapest_first refuses a column it cannot rank", category="edge", concept="val.pe",
       feedback="Only the four columns of the table have a defined direction. Anything else should raise "
       "ValueError rather than guess.")
def unknown_column(s):
    table = pd.DataFrame({"pe": [10.0], "earnings_yield": [0.1], "normalised_pe": [10.0], "normalised_earnings_yield": [0.1]},
                         index=pd.Index(["AMM"], name="ticker"))
    expect.raises(ValueError, s.fn("cheapest_first"), table, "market_cap_m", what="cheapest_first(table, 'market_cap_m')")


@check("The inputs are not changed", category="quality", concept="ds.missing_data",
       feedback="Filter and reindex copies; never add columns to the caller's tables or sort them in place.")
def no_mutation(s):
    s.expect_no_mutation("normalised_multiples", *load(MATERIALS))
