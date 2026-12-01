import csv

import numpy as np

from qcheck import CheckFailed, check, expect, short

FEED = "prices_feed_with_gaps.csv"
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

def reference_feed():
    """The feed as a dict of (date, ticker) -> close, read independently of the player's loader."""
    if "feed" not in _CACHE:
        with open(FEED, encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        cells = {(row["date"], row["ticker"]): float(row["close"]) for row in rows if row["close"].strip()}
        dates = sorted({row["date"] for row in rows})
        tickers = sorted({row["ticker"] for row in rows})
        closes = np.array([[cells.get((date, ticker), np.nan) for ticker in tickers] for date in dates])
        _CACHE["feed"] = (dates, tickers, closes)
    dates, tickers, closes = _CACHE["feed"]
    return list(dates), list(tickers), closes.copy()


def kind(value):
    return "a NumPy array" if isinstance(value, np.ndarray) else f"a {type(value).__name__}"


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


def loaded(s, path=FEED, what=None):
    """Call load_feed and check the shape of what it returns."""
    what = what or f'load_feed("{path}")'
    result = call(s, "load_feed", path)
    expect.true(
        isinstance(result, tuple) and len(result) == 3,
        f"`{what}` should return a tuple of three things, (dates, tickers, closes), but it returned {short(result)}.",
    )
    dates, tickers, closes = result
    for name, value in [("dates", dates), ("tickers", tickers)]:
        expect.true(
            isinstance(value, list) and all(isinstance(item, str) for item in value),
            f"The {name} returned by `{what}` should be a list of text, but it is {short(value)} ({type(value).__name__}).",
        )
    expect.true(
        isinstance(closes, np.ndarray),
        f"The closes returned by `{what}` should be a NumPy array, but they are a {type(closes).__name__}.",
    )
    return dates, tickers, closes


def write_feed(path, lines):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write("date,ticker,close,volume\n" + "".join(line + "\n" for line in lines))


def untouched(s, name, *args):
    """Call the player's function on the arrays themselves (no copies) and confirm none of them changed."""
    saved = [arg.copy() if isinstance(arg, np.ndarray) else list(arg) for arg in args]
    try:
        s.fn(name)(*args)
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(f"`{name}` raised {type(error).__name__}: {error}") from None
    for arg, before in zip(args, saved):
        if isinstance(arg, np.ndarray):
            expect.true(
                np.array_equal(arg, before, equal_nan=True),
                f"`{name}` changed the `closes` array it was given. The caller's prices must come back exactly "
                "as they were: build what you need in a new array, or take a `.copy()` first.",
            )


@check(
    "load_feed: 250 dates, 12 tickers and a (250, 12) float matrix",
    concept="ds.numpy_arrays",
    feedback="`dates` and `tickers` are the sorted, distinct values of those columns, and `closes` has one "
    "row per date and one column per ticker. Its dtype has to be float: only a float array can hold NaN.",
)
def shape_of_the_feed(s):
    dates, tickers, closes = loaded(s)
    expect.equal(len(dates), 250, what="len(dates)")
    expect.equal((dates[0], dates[-1]), ("2025-11-17", "2026-10-30"), what="(dates[0], dates[-1])")
    expect.equal(tickers, reference_feed()[1], what="tickers")
    expect.true(closes.shape == (250, 12), f"`closes` has shape {closes.shape}; it should be (250, 12).")
    expect.true(closes.dtype == np.float64, f"`closes` has dtype {closes.dtype}; it should be float64.")


@check(
    "load_feed: a missing row and a blank close are both NaN",
    concept="ds.numpy_indexing",
    feedback="Start from `np.full((len(dates), len(tickers)), np.nan)` and assign each close to "
    "`closes[row_of[date], column_of[ticker]]`. A row that never arrives leaves its NaN in place, and a "
    "blank close, which `float()` cannot read, should be skipped so that it does too.",
)
def holes_are_nan(s):
    dates, tickers, closes = loaded(s)
    expect.true(closes.shape == (250, 12), f"`closes` has shape {closes.shape}; it should be (250, 12).")
    cell = lambda date, ticker: closes[dates.index(date), tickers.index(ticker)]  # noqa: E731
    expect.true(
        bool(np.isnan(cell("2025-11-21", "PNF"))),
        f"PNF has no row for 2025-11-21, so its cell should be NaN, but it is {float(cell('2025-11-21', 'PNF'))!r}.",
    )
    expect.true(
        bool(np.isnan(cell("2026-01-07", "GRB"))),
        f"GRB's close for 2026-01-07 is blank, so its cell should be NaN, but it is {float(cell('2026-01-07', 'GRB'))!r}.",
    )
    expect.close(cell("2025-11-17", "ALD"), 58.99, what='the close of ALD on 2025-11-17')
    expect.equal(int(np.isnan(closes).sum()), 25, what="the number of NaN in closes")


@check(
    "load_feed: every close is in the row of its date and the column of its ticker",
    concept="py.loops",
    feedback="Place each close by looking up its date's row and its ticker's column. Counting rows as they "
    "go past, or appending in file order, slides every later close along by one as soon as a row is missing.",
)
def every_cell(s):
    dates, tickers, closes = loaded(s)
    ref_dates, ref_tickers, expected = reference_feed()
    expect.true(closes.shape == expected.shape, f"`closes` has shape {closes.shape}; it should be {expected.shape}.")
    for t in range(len(ref_dates)):
        for j in range(len(ref_tickers)):
            got, want = float(closes[t, j]), float(expected[t, j])
            if (np.isnan(got) != np.isnan(want)) or (not np.isnan(want) and abs(got - want) > 1e-9):
                raise CheckFailed(
                    f"The close of {ref_tickers[j]} on {ref_dates[t]}, `closes[{t}, {j}]`, should be {want!r}, "
                    f"but it is {got!r}."
                )


@check(
    "gaps_per_ticker: the holes in each ticker's column, counted as integers",
    concept="ds.numpy_aggregation",
    feedback="`np.isnan(closes)` is a mask of the holes, and summing a mask counts its `True` values. Sum "
    "down the days, `axis=0`, to keep one count per ticker. Counts are whole numbers: the result should "
    "have an integer dtype.",
)
def gap_counts(s):
    dates, tickers, closes = reference_feed()
    result = call(s, "gaps_per_ticker", closes)
    expect_array(result, [1, 3, 5, 2, 0, 3, 0, 4, 3, 1, 1, 2], "gaps_per_ticker(closes)")
    expect.true(
        result.dtype.kind in "iu",
        f"`gaps_per_ticker(closes)` has dtype {result.dtype}; a count of holes should be an integer.",
    )


@check(
    "gap_dates: the 25 days with a hole, as a list of dates",
    concept="ds.numpy_indexing",
    feedback="`np.isnan(closes).any(axis=1)` is True for each day with at least one hole. Used as a mask "
    "on `np.array(dates)` it keeps exactly those dates; `.tolist()` turns the result back into a list.",
)
def days_with_holes(s):
    dates, tickers, closes = reference_feed()
    result = call(s, "gap_dates", dates, closes)
    expect.true(
        isinstance(result, list),
        f"`gap_dates(dates, closes)` should return a list, but it returned {kind(result)}. `.tolist()` converts.",
    )
    expected = [dates[t] for t in range(len(dates)) if any(np.isnan(closes[t, j]) for j in range(len(tickers)))]
    expect.equal(len(result), len(expected), what="len(gap_dates(dates, closes))")
    expect.equal([str(item) for item in result], expected, what="gap_dates(dates, closes)")
    expect.true(all(type(item) is str for item in result), "Each date in the list should be plain text (str).")


@check(
    "gap_dates and gaps_per_ticker: a matrix with no holes has none",
    category="edge",
    concept="ds.numpy_aggregation",
)
def no_holes(s):
    closes = np.array([[10.0, 20.0], [10.5, 19.0], [11.0, 19.5]])
    result = call(s, "gap_dates", ["2026-11-02", "2026-11-03", "2026-11-04"], closes)
    expect.true(isinstance(result, list), f"`gap_dates(...)` should return a list, but it returned {kind(result)}.")
    expect.equal(result, [], what="gap_dates(dates, closes) for a matrix with no holes")
    expect_array(call(s, "gaps_per_ticker", closes), [0, 0], "gaps_per_ticker(closes)")


@check(
    "high_low: each ticker's highest and lowest close, holes left out",
    concept="ds.numpy_aggregation",
    feedback="`closes.max(axis=0)` is NaN for every ticker with a hole, because NaN poisons any arithmetic. "
    "`np.nanmax` and `np.nanmin` skip the holes. Both go down the days, `axis=0`.",
)
def highs_and_lows(s):
    dates, tickers, closes = reference_feed()
    result = call(s, "high_low", closes)
    expect.true(
        isinstance(result, tuple) and len(result) == 2,
        f"`high_low(closes)` should return a tuple (highs, lows), but it returned {short(result)}.",
    )
    highs = [max(v for v in closes[:, j] if not np.isnan(v)) for j in range(len(tickers))]
    lows = [min(v for v in closes[:, j] if not np.isnan(v)) for j in range(len(tickers))]
    expect_array(result[0], highs, "high_low(closes)[0]")
    expect_array(result[1], lows, "high_low(closes)[1]")


@check(
    "The closes passed in are exactly the same afterwards",
    category="quality",
    concept="ds.numpy_indexing",
    feedback="A function that fills or overwrites holes in the array it was given changes the caller's "
    "data: assigning through a slice or a mask writes into the original. Work on a `.copy()` if you need "
    "to change anything.",
)
def inputs_untouched(s):
    dates, tickers, closes = reference_feed()
    untouched(s, "gaps_per_ticker", closes)
    untouched(s, "gap_dates", dates, closes)
    untouched(s, "high_low", closes)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.loops",
    feedback="A hidden case reads a small feed whose rows arrive out of order: a late correction appended "
    "at the end, tickers in no particular order, and a ticker with no row at all on the first date. Dates "
    "and tickers are sorted, and every close goes to the row and column its own date and ticker name, "
    "wherever it sits in the file.",
)
def rows_out_of_order(s):
    write_feed(
        "hidden_resend.csv",
        [
            "2026-11-03,VRC,61.20,1000",
            "2026-11-02,QLN,118.40,1000",
            "2026-11-03,ALD,70.10,1000",
            "2026-11-02,ALD,69.80,1000",
            "2026-11-04,QLN,,1000",
            "2026-11-04,ALD,70.55,1000",
            "2026-11-04,VRC,62.05,1000",
            "2026-11-03,QLN,119.10,1000",
        ],
    )
    dates, tickers, closes = loaded(s, "hidden_resend.csv", "load_feed(...)")
    expect.equal(dates, ["2026-11-02", "2026-11-03", "2026-11-04"], what="the dates")
    expect.equal(tickers, ["ALD", "QLN", "VRC"], what="the tickers")
    expect_array(
        closes,
        [[69.80, 118.40, np.nan], [70.10, 119.10, 61.20], [70.55, np.nan, 62.05]],
        "the closes",
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.numpy_aggregation",
    feedback="A hidden case includes a ticker for which not a single close arrived. Its count of holes is "
    "the number of days, every day has a hole, and its high and low are NaN: the NaN-aware functions return "
    "NaN for a column that is entirely NaN (with a warning), rather than raising.",
)
def a_ticker_with_nothing(s):
    closes = np.array([[10.0, np.nan, 5.0], [11.0, np.nan, np.nan], [9.5, np.nan, 5.5]])
    expect_array(call(s, "gaps_per_ticker", closes), [0, 3, 1], "gaps_per_ticker(...)")
    result = call(s, "gap_dates", ["2026-11-02", "2026-11-03", "2026-11-04"], closes)
    expect.true(isinstance(result, list), "`gap_dates` should return a list.")
    expect.equal([str(item) for item in result], ["2026-11-02", "2026-11-03", "2026-11-04"], what="gap_dates(...)")
    result = call(s, "high_low", closes)
    expect.true(isinstance(result, tuple) and len(result) == 2, "`high_low` should return a tuple (highs, lows).")
    expect_array(result[0], [11.0, np.nan, 5.5], "the highs")
    expect_array(result[1], [9.5, np.nan, 5.0], "the lows")
