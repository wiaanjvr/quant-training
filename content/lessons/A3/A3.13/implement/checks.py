import csv
import math

import numpy as np
import pandas as pd
from qcheck import CheckFailed, check, expect, short

TOBIAS = {"ALD": 0.30, "NGB": 0.25, "FEL": 0.25, "KSC": 0.20}
NALEDI = {"STC": 0.6, "CFA": 0.4}


# ---- an independent reference: the csv module and plain arithmetic ------------------------------------


def closes_by_date(tickers, start, end):
    """{date: {ticker: close}} for the dates from start to end inclusive, read with the csv module."""
    table = {}
    with open("prices.csv", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["ticker"] in tickers and start <= row["date"] <= end:
                table.setdefault(row["date"], {})[row["ticker"]] = float(row["close"])
    return dict(sorted(table.items()))


def expected_growth(weights, start, end):
    table = closes_by_date(set(weights), start, end)
    dates = list(table)
    value, path = 100.0, {}
    for previous, today in zip(dates, dates[1:]):
        day = sum(w * (table[today][t] / table[previous][t] - 1) for t, w in weights.items())
        value *= 1 + day
        path[today] = value
    return path


def prices_table():
    return pd.read_csv("prices.csv", parse_dates=["date"])


def small_closes():
    dates = pd.to_datetime(["2026-07-01", "2026-07-02", "2026-07-03", "2026-07-06"])
    return pd.DataFrame({"ALD": [50.0, 55.0, 44.0, 44.0], "NGB": [200.0, 190.0, 209.0, 229.9]}, index=dates)


def small_returns():
    dates = pd.to_datetime(["2026-07-02", "2026-07-03", "2026-07-06"])
    return pd.DataFrame({"ALD": [0.10, -0.20, 0.0], "NGB": [-0.05, 0.10, 0.10]}, index=dates)


def as_series(value, what):
    expect.true(value is not None, f"`{what}` returned None. Replace the placeholder body with a `return` of the result.")
    expect.true(isinstance(value, pd.Series), f"`{what}` should return a pandas Series, but it returned {short(value)}.")
    return value


def label(key):
    return str(key.date()) if isinstance(key, pd.Timestamp) else repr(key)


def same_values(actual, expected, what):
    """Compare a Series or DataFrame with expected values, reporting the first difference as a learner reads it."""
    kind = "DataFrame" if isinstance(expected, pd.DataFrame) else "Series"
    expect.true(
        type(actual).__name__ == kind,
        f"`{what}` should be a {kind}, but it is {short(actual)} ({type(actual).__name__}).",
    )
    expect.true(
        len(actual) == len(expected),
        f"`{what}` should have {len(expected)} rows, but it has {len(actual)}. Its first dates are "
        f"{[label(k) for k in list(actual.index)[:3]]}; they should be {[label(k) for k in list(expected.index)[:3]]}.",
    )
    for found, wanted in zip(actual.index, expected.index):
        if not (isinstance(found, pd.Timestamp) and found == wanted):
            raise CheckFailed(
                f"The dates of `{what}` should be {[label(k) for k in list(expected.index)[:3]]}... as dates, "
                f"oldest first; found {label(found)} where {label(wanted)} belongs."
            )
    columns = list(expected.columns) if kind == "DataFrame" else [None]
    if kind == "DataFrame":
        expect.true(
            list(actual.columns) == columns,
            f"The columns of `{what}` should be {columns}; they are {list(actual.columns)}.",
        )
    for column in columns:
        got = (actual if column is None else actual[column]).to_numpy(dtype=float)
        want = (expected if column is None else expected[column]).to_numpy(dtype=float)
        close = np.isclose(got, want, rtol=1e-9, atol=1e-12)
        if not close.all():
            first = int(np.argmax(~close))
            where = label(expected.index[first]) + ("" if column is None else f", {column}")
            raise CheckFailed(f"`{what}` on {where} should be {float(want[first])!r}, but it is {float(got[first])!r}.")


PURE = (
    "A function that changes its arguments carries hidden state, exactly like Tobias's cell [9], which "
    "multiplied `returns` in place: every re-run applied the weights again. Build the result as a new "
    "object, for example `returns[list(weights)] * pd.Series(weights)`, and leave the inputs alone."
)


# ---- checks ------------------------------------------------------------------------------------------


@check(
    "window_closes: one row per date in the window, one column per ticker in the order given",
    concept="se.reproducibility",
    feedback="Keep the rows for the tickers asked for, pivot them to one column per ticker, sort by date, "
    "select the dates from `start` to `end` (`.loc[start:end]` includes both ends) and the columns in the "
    "order of `tickers`.",
)
def window(s):
    what = 'window_closes(prices, ["NGB", "ALD"], "2026-06-30", "2026-07-03")'
    closes = s.call("window_closes", prices_table(), ["NGB", "ALD"], "2026-06-30", "2026-07-03")
    expect.true(closes is not None, f"`{what}` returned None. Replace the placeholder body with a `return` of the result.")
    expect.true(isinstance(closes, pd.DataFrame), f"`{what}` should return a DataFrame, but it returned {short(closes)}.")
    table = closes_by_date({"NGB", "ALD"}, "2026-06-30", "2026-07-03")
    expected = pd.DataFrame(
        {"NGB": [row["NGB"] for row in table.values()], "ALD": [row["ALD"] for row in table.values()]},
        index=pd.to_datetime(list(table)),
    )
    expect.true(
        list(closes.columns) == ["NGB", "ALD"],
        f"The columns of `{what}` should be ['NGB', 'ALD'], in the order asked for; they are {list(closes.columns)}.",
    )
    same_values(closes, expected, what)


@check("daily_returns: simple returns as decimals, the first date dropped", concept="se.reproducibility")
def returns(s):
    result = s.call("daily_returns", small_closes())
    expect.true(result is not None, "`daily_returns(closes)` returned None. Replace the placeholder body with a `return` of the result.")
    expect.true(isinstance(result, pd.DataFrame), f"`daily_returns(closes)` should return a DataFrame, but it returned {short(result)}.")
    same_values(result, small_returns(), "daily_returns(closes)")


@check("portfolio_returns: the weighted sum of each day's returns", concept="se.reproducibility")
def portfolio(s):
    result = as_series(s.call("portfolio_returns", small_returns(), {"ALD": 0.4, "NGB": 0.6}), "portfolio_returns(returns, weights)")
    expected = pd.Series([0.01, -0.02, 0.06], index=small_returns().index)
    same_values(result, expected, 'portfolio_returns(returns, {"ALD": 0.4, "NGB": 0.6})')


@check(
    "portfolio_returns changes neither the returns nor the weights it is given",
    category="quality",
    concept="ds.jupyter",
    feedback=PURE,
)
def portfolio_is_pure(s):
    result = s.expect_no_mutation("portfolio_returns", small_returns(), {"ALD": 0.4, "NGB": 0.6})
    as_series(result, "portfolio_returns(returns, weights)")


@check("growth_of_100: 100 compounded by each day's return", concept="se.reproducibility")
def growth(s):
    daily = pd.Series([0.10, -0.20, 0.05], index=pd.to_datetime(["2026-07-02", "2026-07-03", "2026-07-06"]))
    result = as_series(s.call("growth_of_100", daily), "growth_of_100(portfolio)")
    same_values(result, pd.Series([110.0, 88.0, 92.4], index=daily.index), "growth_of_100(portfolio)")


@check(
    "committee_chart_data rebuilds Q3 2026 for Tobias's weights: 66 days, ending near 104.75",
    category="numerical",
    concept="se.reproducibility",
    feedback="Run the four steps in order: closes for the weights' tickers from `start` to `end`, daily "
    "returns, the portfolio's daily return, growth of 100. The window starts at the close on 30 June, so "
    "the first return is 1 July's.",
)
def committee(s):
    what = 'committee_chart_data(prices, WEIGHTS, "2026-06-30", "2026-09-30")'
    result = as_series(s.call("committee_chart_data", prices_table(), TOBIAS, "2026-06-30", "2026-09-30"), what)
    path = expected_growth(TOBIAS, "2026-06-30", "2026-09-30")
    expect.equal(len(result), len(path), what=f"len({what})")
    same_values(result, pd.Series(list(path.values()), index=pd.to_datetime(list(path))), what)


@check(
    "Run twice, committee_chart_data gives the same answer and leaves the prices as they were",
    category="edge",
    concept="ds.jupyter",
    feedback="This is the test a notebook fails when a cell is run twice. If the second answer differs, "
    "something kept state between the calls or changed an input: a step that modifies the frame it was "
    "given, or a step that drops rows from a variable it reads. " + PURE,
)
def twice(s):
    prices = prices_table()
    before = prices.copy(deep=True)
    run = s.fn("committee_chart_data")
    try:
        first = run(prices, dict(TOBIAS), "2026-06-30", "2026-09-30")
        second = run(prices, dict(TOBIAS), "2026-06-30", "2026-09-30")
    except Exception as exc:
        raise CheckFailed(f"`committee_chart_data(...)` raised {type(exc).__name__}: {exc}") from None
    first = as_series(first, "committee_chart_data(...)")
    same_values(second, first, "the second run of committee_chart_data(...)")
    try:
        pd.testing.assert_frame_equal(prices, before)
    except AssertionError:
        raise CheckFailed("`committee_chart_data` changed the price table it was given.") from None


@check(
    "It works from its arguments alone: another portfolio over another window",
    category="edge",
    concept="se.reproducibility",
    feedback="Every value a function uses must arrive through its parameters. A function that reads the "
    "global `WEIGHTS`, or a window written into its body, answers Tobias's question whatever it is asked: "
    "that is a notebook cell with a `def` in front of it.",
)
def arguments_only(s):
    what = 'committee_chart_data(prices, {"STC": 0.6, "CFA": 0.4}, "2026-03-31", "2026-06-30")'
    result = as_series(s.call("committee_chart_data", prices_table(), NALEDI, "2026-03-31", "2026-06-30"), what)
    path = expected_growth(NALEDI, "2026-03-31", "2026-06-30")
    same_values(result, pd.Series(list(path.values()), index=pd.to_datetime(list(path))), what)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="se.reproducibility",
    feedback="A hidden case passes the price table with its rows shuffled and asks for tickers in an order "
    "that is not alphabetical. The window must come out oldest first, with the columns in the order "
    "asked for, whatever order the rows arrived in.",
)
def shuffled_rows(s):
    prices = prices_table().sample(frac=1.0, random_state=3)
    tickers = ["NGB", "FEL", "ALD"]
    closes = s.call("window_closes", prices, tickers, "2026-09-01", "2026-09-30")
    expect.true(isinstance(closes, pd.DataFrame), "`window_closes` should return a DataFrame.")
    table = closes_by_date(set(tickers), "2026-09-01", "2026-09-30")
    expected = pd.DataFrame({t: [row[t] for row in table.values()] for t in tickers}, index=pd.to_datetime(list(table)))
    expect.true(list(closes.columns) == tickers, "The columns should be in the order asked for.")
    same_values(closes, expected, "window_closes(...)")
    weights = {"NGB": 0.5, "FEL": 0.3, "ALD": 0.2}
    result = as_series(s.call("committee_chart_data", prices, weights, "2026-09-01", "2026-09-30"), "committee_chart_data(...)")
    path = expected_growth(weights, "2026-09-01", "2026-09-30")
    same_values(result, pd.Series(list(path.values()), index=pd.to_datetime(list(path))), "committee_chart_data(...)")
