import csv
import math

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

def reference_load(path):
    """A price file as (dates, tickers, closes), read cell by cell, independently of the player's code."""
    if path not in _CACHE:
        with open(path, encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        cells = {(row["date"], row["ticker"]): float(row["close"]) for row in rows if row["close"].strip()}
        dates = sorted({row["date"] for row in rows})
        tickers = sorted({row["ticker"] for row in rows})
        closes = np.array([[cells.get((date, ticker), np.nan) for ticker in tickers] for date in dates])
        _CACHE[path] = (dates, tickers, closes)
    dates, tickers, closes = _CACHE[path]
    return list(dates), list(tickers), closes.copy()


def reference_screen(dates, tickers, closes, start, end):
    """The specification, one ticker and one day at a time."""
    rows = [t for t, date in enumerate(dates) if start <= date <= end]
    usable = lambda value: not math.isnan(value) and value > 0  # noqa: E731
    ranked, excluded = [], []
    for j, ticker in enumerate(tickers):
        first, last = float(closes[rows[0], j]), float(closes[rows[-1], j])
        if usable(first) and usable(last):
            bad = sum(1 for t in rows if not usable(float(closes[t, j])))
            ranked.append((ticker, last / first - 1, bad))
        else:
            excluded.append(ticker)
    ranked.sort(key=lambda item: (-item[1], item[0]))
    return ranked, excluded


def shown(entry):
    """An entry of the ranked list as a learner would read it, without NumPy's scalar wrappers."""
    try:
        return f"({entry[0]!r}, {float(entry[1]):.6f}, {int(entry[2])})"
    except (TypeError, ValueError, IndexError):
        return short(entry)


def screened(s, dates, tickers, closes, start, end, what):
    """Call price_screen on copies of the arrays and check the shape of what comes back."""
    result = call(s, "price_screen", dates, tickers, closes, start, end)
    expect.true(
        isinstance(result, tuple) and len(result) == 2,
        f"`{what}` should return a tuple (ranked, excluded), but it returned {short(result)}.",
    )
    ranked, excluded = result
    expect.true(isinstance(ranked, list), f"`ranked` should be a list, but it is a {type(ranked).__name__}.")
    expect.true(isinstance(excluded, list), f"`excluded` should be a list, but it is a {type(excluded).__name__}.")
    for entry in ranked:
        expect.true(
            isinstance(entry, tuple) and len(entry) == 3,
            f"Each entry of `ranked` should be a tuple (ticker, window_return, unusable_days), but one is {short(entry)}.",
        )
    return ranked, excluded


def expect_screen(s, dates, tickers, closes, start, end, what):
    ranked, excluded = screened(s, dates, tickers, closes, start, end, what)
    want_ranked, want_excluded = reference_screen(dates, tickers, closes, start, end)
    expect.equal([str(item) for item in excluded], want_excluded, what=f"the excluded list of {what}")
    expect.equal(len(ranked), len(want_ranked), what=f"the number of tickers ranked by {what}")
    for position, (entry, want) in enumerate(zip(ranked, want_ranked)):
        ticker, value, days = entry
        ok = (
            str(ticker) == want[0]
            and isinstance(value, (int, float, np.number))
            and math.isclose(float(value), want[1], rel_tol=0, abs_tol=1e-9)
            and isinstance(days, (int, np.integer))
            and int(days) == want[2]
        )
        if not ok:
            raise CheckFailed(
                f"Entry {position} of the ranked list of `{what}` should be {shown(want)}, but it is {shown(entry)}."
            )
    return ranked, excluded


def untouched(s, *args):
    """Call price_screen on the caller's own arrays, not copies, and confirm closes is unchanged."""
    dates, tickers, closes, start, end = args
    before = closes.copy()
    try:
        s.fn("price_screen")(dates, tickers, closes, start, end)
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(f"`price_screen` raised {type(error).__name__}: {error}") from None
    expect.true(
        np.array_equal(closes, before, equal_nan=True),
        "`price_screen` changed the `closes` it was given. Assigning through a slice writes into the array the "
        "slice came from, because a slice is a view. Select with a mask, which gives a copy, or take a "
        "`.copy()` before you change anything.",
    )


def small_book():
    """Five days of four tickers with a gap, a suspension at 0.00 and a negative price."""
    dates = ["2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05", "2026-11-06"]
    tickers = ["ALD", "KSC", "QLN", "VRC"]
    closes = np.array(
        [
            [70.00, 0.00, 118.00, 60.00],
            [70.70, 30.00, np.nan, 61.20],
            [np.nan, 30.60, 119.00, 0.00],
            [72.10, 31.20, 121.00, -1.00],
            [73.50, 31.50, 123.90, 63.00],
        ]
    )
    return dates, tickers, closes


@check(
    "The one-year window on the firm's prices ranks all 60 tickers, highest return first",
    concept="fin.simple_return",
    feedback="The window return is the close on the window's last row over the close on its first row, minus "
    "one, for every ticker at once. Sort by the return, highest first, with the ticker as the tie-breaker.",
)
def one_year(s):
    dates, tickers, closes = reference_load("prices.csv")
    ranked, excluded = expect_screen(
        s, dates, tickers, closes, "2025-10-30", "2026-10-30", 'price_screen(dates, tickers, closes, "2025-10-30", "2026-10-30")'
    )


@check(
    "A window in the middle of the history is chosen by its dates",
    concept="ds.numpy_indexing",
    feedback="The window is the rows whose date is from `start` to `end`, both included. "
    "`np.array(dates) >= start` compares every date with the text of `start`; combine two such masks with `&` "
    "and select those rows.",
)
def bear_market(s):
    dates, tickers, closes = reference_load("prices.csv")
    expect_screen(
        s, dates, tickers, closes, "2024-01-24", "2024-05-21", 'price_screen(dates, tickers, closes, "2024-01-24", "2024-05-21")'
    )


@check(
    "On the vendor feed, gaps at the window's ends exclude a ticker and gaps inside it are counted",
    concept="ds.numpy_aggregation",
    feedback="GRB has no close on the window's first day and JNF none on its last, so neither has a return. "
    "For everyone else, count the unusable closes down the days of the window, `axis=0`: a mask of the "
    "usable closes, negated and summed.",
)
def feed_with_holes(s):
    dates, tickers, closes = reference_load("prices_feed_with_gaps.csv")
    ranked, excluded = expect_screen(
        s, dates, tickers, closes, "2026-01-07", "2026-10-15", 'price_screen(dates, tickers, closes, "2026-01-07", "2026-10-15")'
    )


@check(
    "Zero and negative closes are unusable, exactly like gaps",
    concept="ds.numpy_indexing",
    feedback="A close is usable only when it is above zero. `window > 0` is False for a suspended 0.00, for a "
    "negative price and for NaN alike, so one comparison finds every unusable close. A ticker with an "
    "unusable close on the first or the last day of the window is excluded.",
)
def suspended_prices(s):
    dates, tickers, closes = small_book()
    expect_screen(s, dates, tickers, closes, "2026-11-02", "2026-11-06", "price_screen(...) on a five-day book")


@check(
    "The result is a tuple of two lists, with (ticker, return, count) entries",
    category="quality",
    concept="ds.numpy_arrays",
    feedback="`ranked` holds tuples of a ticker (text), a window return (a number) and a count of days (a whole "
    "number); `excluded` holds tickers. `.tolist()` turns an array of NumPy values into ordinary Python ones.",
)
def result_shape(s):
    dates, tickers, closes = small_book()
    ranked, excluded = screened(s, dates, tickers, closes, "2026-11-02", "2026-11-06", "price_screen(...)")
    expect.true(len(ranked) > 0, "`ranked` is empty for a window in which ALD and QLN both have returns.")
    for entry in ranked:
        expect.true(isinstance(entry[0], str), f"The ticker in {shown(entry)} should be text.")
        expect.true(
            isinstance(entry[2], (int, np.integer)) and not isinstance(entry[2], bool),
            f"The count of unusable days in {shown(entry)} should be a whole number, not {type(entry[2]).__name__}.",
        )
    expect.true(all(isinstance(ticker, str) for ticker in excluded), "Each excluded ticker should be text.")


@check(
    "closes is exactly the same after the screen has run",
    category="quality",
    concept="ds.numpy_indexing",
    feedback="Writing NaN over the bad prices of a slice writes into the price history itself, because a slice "
    "is a view. You never need to change `closes`: a mask can describe the bad prices without altering them.",
)
def closes_untouched(s):
    dates, tickers, closes = small_book()
    untouched(s, dates, tickers, closes, "2026-11-02", "2026-11-06")
    untouched(s, dates, tickers, closes, "2026-11-03", "2026-11-05")


@check(
    "A window with no prices in it raises ValueError",
    category="edge",
    concept="ds.numpy_indexing",
    feedback="A weekend, or a window whose end comes before its start, selects no rows. With no first and last "
    "day there is no return to compute, and an empty screen would look like a universe in which nothing "
    "qualified. Test whether the window mask has any `True` in it and raise `ValueError` if not.",
)
def empty_window(s):
    dates, tickers, closes = reference_load("prices.csv")
    expect.raises(
        ValueError,
        s.fn("price_screen"),
        dates,
        tickers,
        closes,
        "2026-01-03",
        "2026-01-04",
        what='price_screen(dates, tickers, closes, "2026-01-03", "2026-01-04")',
    )
    expect.raises(
        ValueError,
        s.fn("price_screen"),
        dates,
        tickers,
        closes,
        "2026-06-30",
        "2026-06-01",
        what='price_screen(dates, tickers, closes, "2026-06-30", "2026-06-01")',
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.numpy_indexing",
    feedback="A hidden case uses windows whose ends are not trading days: a start and an end that fall on "
    "weekends, and a window that begins before the first date in the data. The window is whatever rows fall "
    "between the two dates. Looking a date up with `dates.index(...)` fails when that exact day has no "
    "prices; comparing the dates as text does not.",
)
def ends_on_non_trading_days(s):
    dates, tickers, closes = reference_load("prices.csv")
    expect_screen(s, dates, tickers, closes, "2026-01-03", "2026-01-31", "price_screen(...)")
    expect_screen(s, dates, tickers, closes, "2023-06-01", "2023-11-07", "price_screen(...)")
    dates, tickers, closes = reference_load("prices_feed_with_gaps.csv")
    expect_screen(s, dates, tickers, closes, "2025-11-15", "2026-11-30", "price_screen(...)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.numpy_aggregation",
    feedback="A hidden case uses a window that is a single day long, in which the first and last day are the "
    "same row, so every ticker with a usable close returns exactly 0.0 and the alphabetical tie-break decides "
    "the whole order. It also includes a ticker whose every close in the window is a gap, which is excluded, "
    "and a window in which no ticker at all has a return, which gives an empty ranked list rather than an error.",
)
def one_day_and_nothing_usable(s):
    dates, tickers, closes = small_book()
    closes = closes[:, [3, 2, 0, 1]]
    tickers = ["VRC", "QLN", "ALD", "KSC"]
    closes[:, 2] = np.nan
    expect_screen(s, dates, tickers, closes, "2026-11-04", "2026-11-04", "price_screen(...)")
    expect_screen(s, dates, tickers, closes, "2026-11-03", "2026-11-04", "price_screen(...)")
    nothing = np.array([[0.00, np.nan, 41.20], [12.10, 8.40, np.nan]])
    ranked, excluded = expect_screen(
        s, ["2026-11-02", "2026-11-03"], ["MSG", "OKG", "LKD"], nothing, "2026-11-02", "2026-11-03", "price_screen(...)"
    )
    expect.equal(len(ranked), 0, what="the number of tickers ranked")
