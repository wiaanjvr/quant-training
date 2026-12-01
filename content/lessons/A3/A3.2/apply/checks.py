import csv
import time

import numpy as np

from qcheck import CheckFailed, check, expect, short

FACTOR = 5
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


def notebook_loop(closes):
    """The checks' own copy of Tobias's drawdowns_loop: the oracle and the baseline for timing."""
    days, names = closes.shape
    result = np.zeros((days, names))
    for j in range(names):
        peak = closes[0, j]
        for t in range(days):
            price = closes[t, j]
            if price > peak:
                peak = price
            result[t, j] = price / peak - 1
    return result


def reference_paths(seed, paths, days, mean, vol):
    """Simulated value paths as the specification describes them, built with loops over the draws."""
    draws = np.random.default_rng(seed).normal(mean, vol, size=(days, paths))
    values = np.ones((days + 1, paths))
    for t in range(days):
        values[t + 1] = values[t] * (1 + draws[t])
    return values


def reference_breach_share(values, limit):
    worst = notebook_loop(values).min(axis=0)
    return sum(1 for value in worst if value <= limit) / values.shape[1]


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
            f"{float(actual)!r}. An aggregation such as `.min()` without an `axis` collapses every axis at once."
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


def expect_fraction(actual, expected, what):
    expect.true(
        isinstance(actual, (float, np.floating)),
        f"`{what}` should give a fraction as a float, but it gave {actual!r} ({type(actual).__name__}).",
    )
    expect.close(float(actual), expected, tol=1e-12, what=what)


def best_of_three(fn, *args):
    best = float("inf")
    for _ in range(3):
        start = time.perf_counter()
        fn(*args)
        best = min(best, time.perf_counter() - start)
    return best


SMALL = np.array([[100.0, 50.0], [120.0, 40.0], [90.0, 45.0], [130.0, 60.0]])


@check(
    "drawdowns: the fall from each column's running peak, day by day",
    concept="py.accumulators",
    feedback="A drawdown is the price over the highest price so far, minus one. The running peak of every "
    "column at once is `np.maximum.accumulate(closes, axis=0)`, which has the same shape as `closes`, so the "
    "division needs no broadcasting at all. The maximum of the whole column, `closes.max(axis=0)`, is a peak "
    "from the future.",
)
def drawdowns_small(s):
    expect_array(
        call(s, "drawdowns", SMALL),
        [[0.0, 0.0], [0.0, -0.2], [-0.25, -0.1], [0.0, 0.0]],
        "drawdowns(closes)",
    )


@check(
    "drawdowns: the same answers as Tobias's notebook on the whole universe",
    concept="ds.numpy_vectorisation",
    feedback="The result should agree with `drawdowns_loop(closes)` at every day and ticker, shape `(783, 60)`.",
)
def drawdowns_match_notebook(s):
    dates, tickers, closes = reference_prices()
    expect_array(call(s, "drawdowns", closes), notebook_loop(closes), "drawdowns(closes)", tol=1e-12)


@check(
    f"drawdowns is at least {FACTOR} times faster than Tobias's loop on the price matrix",
    category="efficiency",
    concept="ds.numpy_vectorisation",
    feedback="A Python loop pays the interpreter's cost for each of the 46,980 prices. A whole-array "
    "expression pays it once per operation and does the arithmetic in compiled code. If your version still "
    "visits prices one at a time, even through NumPy indexing, it is the loop in a different form.",
)
def drawdowns_fast(s):
    dates, tickers, closes = reference_prices()
    result = call(s, "drawdowns", closes)
    expect.true(
        isinstance(result, np.ndarray) and result.shape == closes.shape,
        "`drawdowns(closes)` should give an array of shape (783, 60) before its speed is worth measuring.",
    )
    loop = best_of_three(notebook_loop, closes)
    yours = s.seconds("drawdowns", closes)
    budget = loop / FACTOR
    expect.true(
        yours <= budget,
        f"`drawdowns(closes)` took {yours * 1000:.2f} ms at best. Tobias's loop took {loop * 1000:.2f} ms on the "
        f"same machine just now, so the limit is {budget * 1000:.2f} ms, five times faster.",
    )


@check(
    "max_drawdowns: each column's worst fall, never above zero",
    concept="py.accumulators",
    feedback="The worst drawdown of each column is the minimum of its drawdowns down the days, `axis=0`, "
    "which leaves one value per column. Drawdowns are zero or negative, so the worst is the most negative.",
)
def worst_falls(s):
    expect_array(call(s, "max_drawdowns", SMALL), [-0.25, -0.2], "max_drawdowns(closes)")
    dates, tickers, closes = reference_prices()
    expect_array(
        call(s, "max_drawdowns", closes), notebook_loop(closes).min(axis=0), "max_drawdowns(closes)", tol=1e-12
    )


@check(
    "simulate_paths: shape (days + 1, paths), every path starting at 1.0",
    concept="ds.numpy_arrays",
    feedback="Each path is a value compounded day by day, `np.cumprod(1 + returns, axis=0)`, which gives "
    "`days` rows. The starting value is a row of its own, so stack a row of ones on top with "
    "`np.concatenate`. Compounding runs down each column, axis 0, not across the paths.",
)
def paths_shape(s):
    values = call(s, "simulate_paths", 3, 4, 5, 0.0, 0.01)
    expect.true(isinstance(values, np.ndarray), "`simulate_paths(3, 4, 5, 0.0, 0.01)` should return a NumPy array.")
    expect.true(
        values.shape == (6, 4),
        f"`simulate_paths(3, 4, 5, 0.0, 0.01)` has shape {values.shape}; five days of four paths, with the "
        "starting row, is (6, 4).",
    )
    expect_array(values[0], [1.0, 1.0, 1.0, 1.0], "simulate_paths(3, 4, 5, 0.0, 0.01)[0]")
    expect_array(values, reference_paths(3, 4, 5, 0.0, 0.01), "simulate_paths(3, 4, 5, 0.0, 0.01)", tol=1e-12)


@check(
    "simulate_paths: reproducible from its seed, drawn exactly as specified, global state untouched",
    concept="ds.numpy_random",
    feedback="Create the generator inside the function from `seed` and draw every return in one call, "
    "`rng.normal(mean, vol, size=(days, paths))`. The same seed with another shape, `(paths, days)`, or with "
    "the draws made one path at a time, gives different paths, and Ingrid could not reproduce your figure. "
    "`np.random.seed` would also disturb everyone else's random numbers.",
)
def paths_reproducible(s):
    np.random.seed(2026)
    expected_next = np.random.random()
    np.random.seed(2026)
    first = call(s, "simulate_paths", 2026, 300, 261, 0.0003, 0.009)
    expect.true(
        np.random.random() == expected_next,
        "`simulate_paths` moved NumPy's global random stream: it seeded it or drew from it.",
    )
    expect_array(first, reference_paths(2026, 300, 261, 0.0003, 0.009), "simulate_paths(2026, 300, 261, 0.0003, 0.009)", tol=1e-12)
    again = call(s, "simulate_paths", 2026, 300, 261, 0.0003, 0.009)
    expect.true(np.array_equal(first, again), "Two calls with the same arguments gave different paths.")
    other = call(s, "simulate_paths", 2027, 300, 261, 0.0003, 0.009)
    expect.true(not np.array_equal(first, other), "Seeds 2026 and 2027 gave the same paths.")


@check(
    "breach_share: the fraction of paths whose worst fall reaches the limit",
    concept="ds.numpy_vectorisation",
    feedback="Find each path's worst drawdown (a column is a path, so this is `max_drawdowns(values)`), "
    "compare the result with `limit` to get a mask, and take its mean: the fraction of `True`, as a float.",
)
def breach_fraction(s):
    values = np.array(
        [[1.00, 1.00, 1.00, 1.00], [0.90, 1.10, 0.95, 0.70], [0.80, 1.00, 1.00, 0.75], [1.00, 1.20, 0.90, 0.80]]
    )
    expect_fraction(call(s, "breach_share", values, -0.15), 0.5, "breach_share(values, -0.15)")
    expect_fraction(call(s, "breach_share", values, -0.05), 1.0, "breach_share(values, -0.05)")
    expect_fraction(call(s, "breach_share", values, -0.40), 0.0, "breach_share(values, -0.40)")


@check(
    "A fall on the very first simulated day counts as a drawdown from the starting value",
    category="edge",
    concept="fin.compounding",
    feedback="A path that loses 20% on its first day has fallen 20% from where it started. That is only "
    "visible if the starting value of 1.0 is part of the path: without the first row of ones, the first "
    "simulated value becomes the peak and the fall disappears.",
)
def first_day_fall(s):
    values = call(s, "simulate_paths", 41, 2000, 1, 0.0, 0.10)
    expect.true(
        isinstance(values, np.ndarray) and values.shape == (2, 2000),
        f"`simulate_paths(41, 2000, 1, 0.0, 0.10)` should have shape (2, 2000), but it has "
        f"{getattr(values, 'shape', None)}.",
    )
    expected = reference_breach_share(reference_paths(41, 2000, 1, 0.0, 0.10), -0.15)
    expect_fraction(call(s, "breach_share", values, -0.15), expected, "breach_share(simulate_paths(41, 2000, 1, 0.0, 0.10), -0.15)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.accumulators",
    feedback="A hidden case uses price matrices of unusual shapes: a single day, a single ticker, and a "
    "share that rises every day and so never has a drawdown. The running peak handles all three without "
    "special cases; code that assumes at least two days, or that drops an axis, does not.",
)
def thin_matrices(s):
    expect_array(call(s, "drawdowns", np.array([[41.0, 7.5, 300.0]])), [[0.0, 0.0, 0.0]], "drawdowns(...)")
    expect_array(call(s, "max_drawdowns", np.array([[41.0, 7.5, 300.0]])), [0.0, 0.0, 0.0], "max_drawdowns(...)")
    single = np.array([[20.0], [25.0], [15.0], [30.0], [24.0]])
    expect_array(call(s, "drawdowns", single), [[0.0], [0.0], [-0.4], [0.0], [-0.2]], "drawdowns(...)")
    rising = np.array([[10.0, 10.0], [11.0, 9.0], [12.0, 9.5], [13.0, 12.0]])
    expect_array(call(s, "max_drawdowns", rising), [0.0, -0.1], "max_drawdowns(...)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.numpy_random",
    feedback="A hidden case simulates a single path, and another simulates many paths of a single day. "
    "Shapes `(days + 1, 1)` and `(2, paths)` should come from the same code as any other, with no axis "
    "dropped, and the share should still be a fraction of the paths.",
)
def thin_simulations(s):
    one = call(s, "simulate_paths", 8, 1, 30, 0.0002, 0.02)
    expect_array(one, reference_paths(8, 1, 30, 0.0002, 0.02), "simulate_paths(...)", tol=1e-12)
    values = reference_paths(9, 500, 1, -0.01, 0.05)
    expect_fraction(call(s, "breach_share", values, -0.05), reference_breach_share(values, -0.05), "breach_share(...)")
