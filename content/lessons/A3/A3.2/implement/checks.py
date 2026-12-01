import csv

import numpy as np

from qcheck import CheckFailed, check, expect, short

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
    """prices.csv as a days-by-tickers matrix, read cell by cell, independently of the player's code."""
    if "prices" not in _CACHE:
        with open("prices.csv", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        cells = {(row["date"], row["ticker"]): float(row["close"]) for row in rows}
        dates = sorted({row["date"] for row in rows})
        tickers = sorted({row["ticker"] for row in rows})
        _CACHE["prices"] = (dates, tickers, np.array([[cells[(d, t)] for t in tickers] for d in dates]))
    dates, tickers, closes = _CACHE["prices"]
    return list(dates), list(tickers), closes.copy()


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
            f"{float(actual)!r}. An aggregation such as `.sum()` without an `axis` collapses every axis at once."
        )
    if not isinstance(actual, np.ndarray):
        raise CheckFailed(
            f"`{what}` should give a NumPy array, but it gave a {type(actual).__name__}. Arithmetic on arrays "
            "already returns arrays: no loop or `list()` is needed."
        )
    if actual.shape != expected.shape:
        raise CheckFailed(f"`{what}` has shape {actual.shape}; it should have shape {expected.shape}.")
    values = actual.astype(float)
    gaps, expected_gaps = np.isnan(values), np.isnan(expected)
    bad = (gaps != expected_gaps) | (~expected_gaps & ~np.isclose(values, expected, rtol=0, atol=tol))
    if bad.any():
        index = tuple(np.argwhere(bad)[0])
        raise CheckFailed(
            f"`{what}{where(index)}` should be {float(expected[index])!r}, but it is {float(values[index])!r}."
        )


@check(
    "growth_of_100: every ticker starts at 100 and moves with its price",
    concept="ds.numpy_broadcasting",
    feedback="`closes[0]` has shape `(n,)`, which lines up with the columns of a `(T, n)` matrix, so "
    "`closes / closes[0]` divides every day's row by the first day's prices. Multiply by 100.",
)
def growth_small(s):
    closes = np.array([[50.0, 200.0], [55.0, 180.0], [60.0, 210.0]])
    expect_array(call(s, "growth_of_100", closes), [[100, 100], [110, 90], [120, 105]], "growth_of_100(closes)")


@check(
    "growth_of_100: the whole universe, 783 days of 60 tickers",
    concept="ds.numpy_vectorisation",
    feedback="The result has the shape of the price matrix, `(783, 60)`, and its first row is all 100.",
)
def growth_universe(s):
    dates, tickers, closes = reference_prices()
    table = closes.tolist()
    expected = [[100 * table[t][j] / table[0][j] for j in range(len(tickers))] for t in range(len(dates))]
    expect_array(call(s, "growth_of_100", closes), expected, "growth_of_100(closes)", tol=1e-9)


@check(
    "portfolio_returns: weights against a returns matrix give one return per day",
    concept="fin.portfolio_weights",
    feedback="Multiply the `(T, n)` returns by the `n` weights, which broadcasting reuses for every day, then "
    "add up across the tickers with `.sum(axis=1)`. Summing down the days instead gives one number per "
    "ticker, and `.sum()` with no axis gives a single number for everything.",
)
def weighted(s):
    returns = np.array([[0.01, 0.02], [-0.01, 0.03], [0.00, -0.04]])
    expect_array(call(s, "portfolio_returns", returns, np.array([0.25, 0.75])), [0.0175, 0.02, -0.03], "portfolio_returns(returns, np.array([0.25, 0.75]))")
    expect_array(call(s, "portfolio_returns", returns, [0.5, 0.5]), [0.015, 0.01, -0.02], "portfolio_returns(returns, [0.5, 0.5])")


@check(
    "portfolio_returns: equal weights on the universe give each day's average return",
    concept="ds.numpy_broadcasting",
    feedback="With sixty weights of 1/60, the portfolio's return on each day is the average of that day's "
    "returns: one value for each of the 782 days.",
)
def equal_weights(s):
    dates, tickers, closes = reference_prices()
    returns = closes[1:] / closes[:-1] - 1
    expected = [sum(row) / len(row) for row in returns.tolist()]
    expect_array(call(s, "portfolio_returns", returns, np.full(60, 1 / 60)), expected, "portfolio_returns(returns, equal_weights)")


@check(
    "compound: +50% then -50% leaves 75, not 100",
    concept="fin.compounding",
    feedback="Returns compound: the value after each period is the start value times the running product "
    "of `1 + r`, which is `np.cumprod(1 + returns, axis=0)`. A running sum of the returns would say the fund "
    "is back where it started.",
)
def compound_series(s):
    expect_array(call(s, "compound", np.array([0.5, -0.5]), 100.0), [150.0, 75.0], "compound(np.array([0.5, -0.5]), 100.0)")
    expect_array(
        call(s, "compound", np.array([0.02, 0.0, -0.01, 0.03]), 1_000_000.0),
        [1_020_000.0, 1_020_000.0, 1_009_800.0, 1_040_094.0],
        "compound(np.array([0.02, 0.0, -0.01, 0.03]), 1_000_000.0)",
        tol=1e-6,
    )


@check(
    "compound: a matrix compounds each column down the days",
    category="edge",
    concept="fin.compounding",
    feedback="`np.cumprod` without an axis flattens a matrix into one long series and compounds across "
    "tickers as well as days. `axis=0` runs the product down each column separately and keeps the shape.",
)
def compound_matrix(s):
    returns = np.array([[0.10, 0.00], [0.10, -0.50], [-0.50, 1.00]])
    expect_array(call(s, "compound", returns, 1.0), [[1.1, 1.0], [1.21, 0.5], [0.605, 1.0]], "compound(returns, 1.0)")


@check(
    "relative_to_average: every row averages to zero",
    concept="ds.numpy_broadcasting",
    feedback="A per-day average has shape `(T,)`, which lines up with the tickers, not the days. Keep it as "
    "a column, `returns.mean(axis=1, keepdims=True)` with shape `(T, 1)`, so that it is subtracted from "
    "every return on its own day.",
)
def relative(s):
    returns = np.array([[0.01, 0.03], [0.02, 0.06], [-0.04, 0.00]])
    expect_array(
        call(s, "relative_to_average", returns),
        [[-0.01, 0.01], [-0.02, 0.02], [-0.02, 0.02]],
        "relative_to_average(returns)",
    )
    dates, tickers, closes = reference_prices()
    daily = closes[1:] / closes[:-1] - 1
    result = call(s, "relative_to_average", daily)
    expect_array(result, daily - np.array([[sum(row) / len(row)] for row in daily.tolist()]), "relative_to_average(daily)")


@check(
    "simulate_returns: the same seed gives the same returns, drawn as specified",
    concept="ds.numpy_random",
    feedback="Create the generator inside the function, `rng = np.random.default_rng(seed)`, and draw "
    "`rng.normal(mean, vol, size=days)`. A generator made once outside the function, or no seed at all, "
    "gives different numbers on every call, and nobody can reproduce the figure.",
)
def seeded(s):
    first = call(s, "simulate_returns", 11, 250, 0.0004, 0.012)
    expect_array(first, np.random.default_rng(11).normal(0.0004, 0.012, size=250), "simulate_returns(11, 250, 0.0004, 0.012)", tol=1e-15)
    again = call(s, "simulate_returns", 11, 250, 0.0004, 0.012)
    expect.true(np.array_equal(first, again), "Two calls of `simulate_returns(11, 250, 0.0004, 0.012)` gave different numbers.")
    other = call(s, "simulate_returns", 12, 250, 0.0004, 0.012)
    expect.true(
        isinstance(other, np.ndarray) and not np.array_equal(first, other),
        "`simulate_returns` gave the same numbers for seeds 11 and 12. The seed has to be passed to `default_rng`.",
    )


@check(
    "simulate_returns leaves NumPy's global random state alone",
    category="quality",
    concept="ds.numpy_random",
    feedback="`np.random.seed(...)` and the `np.random.normal(...)` family share one global generator with "
    "every other piece of code in the program. Seeding it changes what someone else's simulation draws; "
    "drawing from it changes what comes next for them. A Generator of your own, from "
    "`np.random.default_rng(seed)`, keeps your stream to yourself.",
)
def global_state(s):
    np.random.seed(2026)
    expected_next = np.random.random()
    np.random.seed(2026)
    call(s, "simulate_returns", 5, 10, 0.0, 0.01)
    expect.true(
        np.random.random() == expected_next,
        "After `simulate_returns(5, 10, 0.0, 0.01)` the global random stream has moved: the function seeded "
        "it or drew from it.",
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.numpy_broadcasting",
    feedback="A hidden case uses a square returns matrix, with as many days as tickers. There a per-day "
    "average of shape `(T,)` lines up with the tickers instead of the days and the subtraction runs without "
    "an error, giving the wrong numbers. Other hidden cases use a single day of prices and a single ticker. "
    "Keep per-day values as a column and aggregate along the axis you mean.",
)
def square_and_thin(s):
    square = np.array([[0.01, 0.02, 0.06], [0.03, -0.03, 0.00], [0.00, 0.00, 0.09]])
    expected = square - np.array([[0.03], [0.0], [0.03]])
    expect_array(call(s, "relative_to_average", square), expected, "relative_to_average(...)")
    expect_array(call(s, "portfolio_returns", square, [0.5, 0.3, 0.2]), [0.023, 0.006, 0.018], "portfolio_returns(...)")
    expect_array(call(s, "growth_of_100", np.array([[42.0, 7.5, 310.0]])), [[100.0, 100.0, 100.0]], "growth_of_100(...)")
    expect_array(call(s, "growth_of_100", np.array([[20.0], [25.0], [15.0]])), [[100.0], [125.0], [75.0]], "growth_of_100(...)")
    expect_array(call(s, "compound", np.array([[0.1], [0.1]]), 50.0), [[55.0], [60.5]], "compound(...)")
