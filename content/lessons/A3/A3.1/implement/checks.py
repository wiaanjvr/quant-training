import csv

import numpy as np

from qcheck import CheckFailed, check, expect, short

AXIS = (
    "The axis you name is the one that disappears. One value per ticker means collapsing the days, "
    "`axis=0`; one value per day means collapsing the tickers, `axis=1`."
)

_CACHE = {}



def describe(value):
    """An argument as a learner would recognise it: small arrays in full, large ones by their shape."""
    if isinstance(value, np.ndarray):
        return f"np.array({value.tolist()})" if value.size <= 6 else f"<array of shape {value.shape}>"
    return short(value)


def call(s, name, *args):
    """s.call, with large arrays described by their shape when the player's function raises."""
    try:
        return s.call(name, *args)
    except CheckFailed as failure:
        text = str(failure)
        if " raised " not in text:
            raise
        label = f"{name}({', '.join(describe(arg) for arg in args)})"
        raise CheckFailed(f"`{label}` raised " + text.split(" raised ", 1)[1], raised=failure.raised) from None

def reference_prices():
    """prices.csv placed cell by cell into a days-by-tickers matrix, independently of the player's loader."""
    if "prices" not in _CACHE:
        with open("prices.csv", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        dates = sorted({row["date"] for row in rows})
        tickers = sorted({row["ticker"] for row in rows})
        row_of = {date: i for i, date in enumerate(dates)}
        column_of = {ticker: j for j, ticker in enumerate(tickers)}
        closes = np.full((len(dates), len(tickers)), np.nan)
        for row in rows:
            closes[row_of[row["date"]], column_of[row["ticker"]]] = float(row["close"])
        _CACHE["prices"] = (dates, tickers, closes)
    dates, tickers, closes = _CACHE["prices"]
    return list(dates), list(tickers), closes.copy()


def loop_returns(closes):
    """Simple returns computed one price at a time, as a reference."""
    table = closes.tolist()
    return [[table[t][j] / table[t - 1][j] - 1 for j in range(len(table[0]))] for t in range(1, len(table))]


def where(index):
    return "[" + ", ".join(str(int(i)) for i in index) + "]"


def expect_array(actual, expected, what, tol=1e-9):
    """An ndarray of the expected shape whose values match, with NaN exactly where NaN is expected."""
    expected = np.asarray(expected, dtype=float)
    if actual is None:
        raise CheckFailed(f"`{what}` gave None. A function with no `return` statement returns None.")
    if isinstance(actual, (np.generic, int, float)) and not isinstance(actual, bool):
        raise CheckFailed(
            f"`{what}` should give an array of shape {expected.shape}, but it gave the single number "
            f"{float(actual)!r}. An aggregation such as `.mean()` without an `axis` collapses every axis at once."
        )
    if not isinstance(actual, np.ndarray):
        raise CheckFailed(
            f"`{what}` should give a NumPy array, but it gave a {type(actual).__name__}. Arithmetic, slicing and "
            "aggregation on an array already return arrays: no loop or `list()` is needed."
        )
    if actual.shape != expected.shape:
        raise CheckFailed(f"`{what}` has shape {actual.shape}; it should have shape {expected.shape}.")
    try:
        values = actual.astype(float)
    except (TypeError, ValueError):
        raise CheckFailed(f"`{what}` should hold numbers, but its dtype is {actual.dtype}.") from None
    gaps, expected_gaps = np.isnan(values), np.isnan(expected)
    bad = (gaps != expected_gaps) | (~expected_gaps & ~np.isclose(values, expected, rtol=0, atol=tol))
    if bad.any():
        index = tuple(np.argwhere(bad)[0])
        raise CheckFailed(
            f"`{what}{where(index)}` should be {float(expected[index])!r}, but it is {float(values[index])!r}."
        )


@check(
    "daily_returns: 100 to 110 to 99 is +10% then -10%",
    concept="fin.simple_return",
    feedback="Each return is today's close over yesterday's, minus one: `closes[1:] / closes[:-1] - 1`. "
    "Swapping the slices measures the change against the wrong day, and forgetting the `- 1` gives growth "
    "factors such as 1.10 instead of returns such as 0.10.",
)
def returns_of_a_series(s):
    result = call(s, "daily_returns", np.array([100.0, 110.0, 99.0]))
    expect_array(result, [0.10, -0.10], "daily_returns(np.array([100.0, 110.0, 99.0]))")


@check(
    "daily_returns: the whole universe at once, one row fewer than the prices",
    concept="ds.numpy_indexing",
    feedback="The slices act on the first axis, the days: `closes[1:]` drops the first day and "
    "`closes[:-1]` the last, so the result has 782 rows and still 60 columns. Slicing the columns as well "
    "would compare each ticker with its neighbour.",
)
def returns_of_the_universe(s):
    dates, tickers, closes = reference_prices()
    expect_array(call(s, "daily_returns", closes), loop_returns(closes), "daily_returns(closes)", tol=1e-12)


@check(
    "prices_for: a ticker's column, found by name",
    concept="py.lists",
    feedback="A ticker is a column, and its position is `tickers.index(ticker)`. `closes[:, j]` is column "
    "`j`, every day; `closes[j]` would be row `j`, every ticker on one day.",
)
def column_by_name(s):
    dates, tickers, closes = reference_prices()
    for ticker in ["ALD", "YRP"]:
        what = f'prices_for("{ticker}", tickers, closes)'
        expect_array(call(s, "prices_for", ticker, tickers, closes), closes[:, tickers.index(ticker)], what)


@check(
    "prices_for: a ticker that is not in the universe raises ValueError",
    category="edge",
    concept="py.lists",
    feedback="`tickers.index(ticker)` raises `ValueError` when the ticker is not in the list. Let it: "
    "returning some other column, or None, would put the wrong prices in front of whoever asked.",
)
def unknown_ticker(s):
    dates, tickers, closes = reference_prices()
    expect.raises(ValueError, s.fn("prices_for"), "XYZ", tickers, closes, what='prices_for("XYZ", tickers, closes)')


@check(
    "period_returns: one return per ticker, from the first day to the last",
    concept="ds.numpy_indexing",
    feedback="`closes[0]` is the first day's row and `closes[-1]` the last day's, each with one close per "
    "ticker. Dividing one by the other works on all sixty tickers at once and leaves shape `(60,)`.",
)
def period(s):
    dates, tickers, closes = reference_prices()
    expected = [closes[-1, j] / closes[0, j] - 1 for j in range(len(tickers))]
    expect_array(call(s, "period_returns", closes), expected, "period_returns(closes)", tol=1e-12)


@check(
    "Compounding your daily returns reproduces your period return, within a tolerance",
    category="numerical",
    concept="py.float_precision",
    feedback="Chaining every daily growth factor, `(1 + r1)(1 + r2)...`, must give the same answer as the "
    "first and last close. The two routes agree to about 1e-15 and not exactly, because each division is "
    "rounded, so they are compared with a tolerance. If they disagree by more, one of the two functions "
    "is measuring something else.",
)
def compounding_agrees(s):
    dates, tickers, closes = reference_prices()
    daily = call(s, "daily_returns", closes)
    period_ = call(s, "period_returns", closes)
    expect.true(
        isinstance(daily, np.ndarray) and isinstance(period_, np.ndarray),
        "`daily_returns` and `period_returns` should both return NumPy arrays.",
    )
    expect.true(
        daily.shape == (782, 60) and period_.shape == (60,),
        f"`daily_returns(closes)` has shape {daily.shape} and `period_returns(closes)` {period_.shape}; "
        "they should be (782, 60) and (60,).",
    )
    chained = np.prod(1 + daily, axis=0) - 1
    expect_array(chained, period_, "(np.prod(1 + daily_returns(closes), axis=0) - 1)", tol=1e-9)


@check(
    "up_day_share: for each ticker, the fraction of days its return was above zero",
    concept="ds.numpy_aggregation",
    feedback=AXIS + " A return of exactly zero is not a rise, so the mask is `returns > 0`, not `>= 0`.",
)
def up_days(s):
    returns = np.array([[0.01, -0.02], [0.0, 0.03], [0.02, 0.01]])
    expect_array(call(s, "up_day_share", returns), [2 / 3, 2 / 3], "up_day_share(returns)")
    dates, tickers, closes = reference_prices()
    daily = np.array(loop_returns(closes))
    expected = [sum(1 for t in range(len(daily)) if daily[t, j] > 0) / len(daily) for j in range(len(tickers))]
    expect_array(call(s, "up_day_share", daily), expected, "up_day_share(daily_returns(closes))")


@check(
    "breadth: for each day, the fraction of tickers that rose",
    concept="ds.numpy_aggregation",
    feedback=AXIS + " Breadth is a fraction between 0 and 1 for each day, so the result has one value per row.",
)
def market_breadth(s):
    returns = np.array([[0.01, -0.02], [0.0, 0.03], [0.02, 0.01]])
    expect_array(call(s, "breadth", returns), [0.5, 0.5, 1.0], "breadth(returns)")
    dates, tickers, closes = reference_prices()
    daily = np.array(loop_returns(closes))
    expected = [sum(1 for j in range(len(tickers)) if daily[t, j] > 0) / len(tickers) for t in range(len(daily))]
    expect_array(call(s, "breadth", daily), expected, "breadth(daily_returns(closes))")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.numpy_arrays",
    feedback="A hidden case uses matrices of unusual shapes: a universe of a single ticker, and a history of "
    "only two days. Keep both axes as they are, slice and aggregate along the axis that has a meaning, and "
    "the shapes follow: one ticker still gives one value per ticker, and two days still give one return per "
    "ticker.",
)
def unusual_shapes(s):
    single = np.array([[50.0], [55.0], [55.0], [44.0]])
    daily = call(s, "daily_returns", single)
    expect_array(daily, [[0.10], [0.0], [-0.20]], "daily_returns(...)")
    expect_array(call(s, "period_returns", single), [-0.12], "period_returns(...)")
    expect_array(call(s, "up_day_share", daily), [1 / 3], "up_day_share(...)")
    expect_array(call(s, "breadth", daily), [1.0, 0.0, 0.0], "breadth(...)")
    two_days = np.array([[20.0, 40.0, 80.0], [21.0, 40.0, 76.0]])
    daily = call(s, "daily_returns", two_days)
    expect_array(daily, [[0.05, 0.0, -0.05]], "daily_returns(...)")
    expect_array(call(s, "breadth", daily), [1 / 3], "breadth(...)")
    expect_array(call(s, "up_day_share", daily), [1.0, 0.0, 0.0], "up_day_share(...)")
