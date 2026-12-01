import math

import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect

FEED = "prices_feed_with_gaps.csv"
TICKERS = ["ALD", "AMM", "CFA", "GRB", "HVU", "JNF", "NGB", "PNF", "QLN", "QWL", "RVD", "SBT"]
MISSING = {"ALD": 1, "AMM": 3, "CFA": 5, "GRB": 2, "HVU": 0, "JNF": 3, "NGB": 0, "PNF": 4, "QLN": 3, "QWL": 1, "RVD": 1, "SBT": 2}
STALE_DATES = ["2026-06-26", "2026-06-29", "2026-06-30", "2026-07-01", "2026-07-02"]
_CACHE = {}


def feed():
    if "feed" not in _CACHE:
        _CACHE["feed"] = pd.read_csv(FEED, parse_dates=["date"])
    return _CACHE["feed"].copy()


def reference_table():
    """Built with set_index, unstack and reindex: a different route from the brief's pivot."""
    if "table" not in _CACHE:
        rows = feed()
        wide = rows.set_index(["date", "ticker"])["close"].unstack()
        calendar = pd.date_range(rows["date"].min(), rows["date"].max(), freq="B", name="date")
        _CACHE["table"] = wide.reindex(calendar)
    return _CACHE["table"].copy()


def python_runs(values, flag):
    """Plain-Python run lengths: for each position, the length of the run of flagged cells it is in."""
    lengths = [0] * len(values)
    start = None
    for position in range(len(values) + 1):
        on = position < len(values) and flag(position)
        if on and start is None:
            start = position
        if not on and start is not None:
            for inside in range(start, position):
                lengths[inside] = position - start
            start = None
    return lengths


def reference_stale(table, min_repeats):
    result = table.copy()
    for ticker in table.columns:
        values = table[ticker].tolist()

        def repeat(i, values=values):
            return i > 0 and not math.isnan(values[i]) and values[i] == values[i - 1]

        lengths = python_runs(values, repeat)
        for position, length in enumerate(lengths):
            if length >= min_repeats:
                result.iloc[position, result.columns.get_loc(ticker)] = np.nan
    return result


def reference_fill(table, limit):
    filled = table.copy()
    audit = []
    for ticker in table.columns:
        last, run = None, 0
        for position, (day, value) in enumerate(table[ticker].items()):
            if math.isnan(value):
                run += 1
                if last is not None and run <= limit:
                    filled.iloc[position, filled.columns.get_loc(ticker)] = last
                    audit.append((day, ticker, last))
            else:
                last, run = value, 0
    audit = pd.DataFrame(sorted(audit), columns=["date", "ticker", "close"])
    return filled, audit


def label(value):
    if isinstance(value, pd.Timestamp):
        return str(value.date())
    return repr(value)


def as_frame(value, what):
    if value is None:
        raise CheckFailed(f"`{what}` returned None. Does the function end with `return`?")
    if not isinstance(value, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned a {type(value).__name__}.")
    return value


def same_frame(actual, expected, what, hint=""):
    """Compare two tables of closes cell by cell, missing values included."""
    actual = as_frame(actual, what)
    if actual.shape != expected.shape:
        raise CheckFailed(
            f"`{what}` has {actual.shape[0]} rows and {actual.shape[1]} columns; it should have "
            f"{expected.shape[0]} rows and {expected.shape[1]} columns. {hint}".strip()
        )
    if list(actual.columns) != list(expected.columns):
        raise CheckFailed(f"The columns of `{what}` should be {list(expected.columns)}; they are {list(actual.columns)}.")
    if not isinstance(actual.index, pd.DatetimeIndex):
        raise CheckFailed(f"The index of `{what}` should be a DatetimeIndex, but it is a {type(actual.index).__name__}.")
    if not actual.index.equals(expected.index):
        for position, (got, want) in enumerate(zip(actual.index, expected.index)):
            if got != want:
                raise CheckFailed(f"Row {position} of `{what}` is labelled {label(got)}; it should be {label(want)}. {hint}".strip())
    got = actual.to_numpy(dtype=float)
    want = expected.to_numpy(dtype=float)
    nan_differs = np.isnan(got) != np.isnan(want)
    if nan_differs.any():
        row, column = np.argwhere(nan_differs)[0]
        where = f"`{what}` on {label(expected.index[row])} for {expected.columns[column]}"
        if np.isnan(want[row, column]):
            raise CheckFailed(f"{where} should be missing (NaN), but it is {float(got[row, column])!r}. {hint}".strip())
        raise CheckFailed(f"{where} should be {float(want[row, column])!r}, but it is missing (NaN). {hint}".strip())
    wrong = ~np.isclose(got, want, rtol=1e-12, atol=1e-12, equal_nan=True)
    if wrong.any():
        row, column = np.argwhere(wrong)[0]
        raise CheckFailed(
            f"`{what}` on {label(expected.index[row])} for {expected.columns[column]} should be "
            f"{float(want[row, column])!r}, but it is {float(got[row, column])!r}. {hint}".strip()
        )


def call_unchanged(s, name, frame, *args):
    before = frame.copy(deep=True)
    try:
        result = s.fn(name)(frame, *args)
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(f"`{name}(...)` raised {type(error).__name__}: {error}") from None
    expect.true(
        frame.equals(before) and list(frame.columns) == list(before.columns) and frame.index.equals(before.index),
        f"`{name}` changed the table it was given. Work on a copy and return the new table.",
    )
    return result


@check(
    "price_table: 250 business days by 12 companies, with all 25 gaps showing",
    concept="ds.missing_data",
    feedback="Only 10 closes are empty in the long file; 15 more rows never arrived. Pivoting turns every "
    "(date, ticker) pair without a row into NaN, so both kinds of gap appear in the table. Convert the "
    "dates first, and give the result one row per business day.",
)
def table_shape(s):
    table = s.call("price_table", feed())
    same_frame(table, reference_table(), "price_table(feed)")
    expect.equal(int(table.isna().sum().sum()), 25, what="price_table(feed).isna().sum().sum()")
    expect.equal(table.index.name, "date", what="price_table(feed).index.name")


@check(
    "price_table keeps a business day on which no row arrived at all",
    category="edge",
    concept="ds.missing_data",
    feedback="`pivot` makes a row for every date that appears in the feed, and only those. If no company "
    "has a row for a day, the day is simply absent, and so is the evidence that anything is missing. "
    "`reindex(pd.bdate_range(first, last))` puts every business day back, as NaN where nothing arrived.",
)
def missing_day(s):
    rows = pd.DataFrame(
        {
            "date": ["2026-03-02", "2026-03-02", "2026-03-03", "2026-03-03", "2026-03-05", "2026-03-05"],
            "ticker": ["BBB", "AAA", "AAA", "BBB", "AAA", "BBB"],
            "close": [20.0, 10.0, 10.5, np.nan, 10.4, 20.2],
            "volume": [100, 200, 210, 120, 190, 110],
        }
    )
    index = pd.DatetimeIndex(["2026-03-02", "2026-03-03", "2026-03-04", "2026-03-05"], name="date")
    expected = pd.DataFrame({"AAA": [10.0, 10.5, np.nan, 10.4], "BBB": [20.0, np.nan, np.nan, 20.2]}, index=index)
    same_frame(
        s.call("price_table", rows),
        expected,
        "price_table(feed) for a feed with no rows at all on 4 March",
        hint="Every business day from the first date to the last should have a row.",
    )


@check(
    "price_table refuses a feed without the columns it needs, and says which",
    category="edge",
    concept="py.validation",
    feedback="A feed that has lost a column is a broken delivery. Check the columns before anything else and "
    "raise `ValueError` with the missing column's name in the message, so that the person who reads the "
    "error knows what to ask the vendor for.",
)
def missing_column(s):
    rows = feed().rename(columns={"close": "last_price"})
    error = expect.raises(ValueError, s.fn("price_table"), rows, what="price_table(a feed whose close column is called last_price)")
    expect.true(
        "close" in str(error),
        f"`price_table` raised ValueError({str(error)!r}). The message should name the missing column, `close`.",
    )


@check(
    "adjust_split: Northgate's closes before the split are halved, and nothing else moves",
    concept="ds.data_cleaning",
    feedback="Before a two-for-one split each share was worth two of today's, so its price must be divided "
    "by two to compare with today's. Select the rows whose date is before the split date in that ticker's "
    "column, divide them by the ratio, and leave the split date itself, later dates and every other ticker "
    "alone. Work on a copy.",
)
def split(s):
    table = reference_table()
    adjusted = as_frame(call_unchanged(s, "adjust_split", table, "NGB", "2026-05-18", 2), 'adjust_split(table, "NGB", "2026-05-18", 2)')
    expected = table.copy()
    expected.loc[expected.index < "2026-05-18", "NGB"] = expected.loc[expected.index < "2026-05-18", "NGB"] / 2
    same_frame(adjusted, expected, 'adjust_split(table, "NGB", "2026-05-18", 2)')
    ngb = adjusted["NGB"]
    expect.close(float(ngb.loc["2025-11-17"]), 217.18, tol=1e-9, what='adjust_split(...)["NGB"]["2025-11-17"]')
    split_day = float(ngb.loc["2026-05-18"] / ngb.loc["2026-05-15"] - 1)
    expect.close(split_day, -0.001693, tol=5e-7, what="NGB's return on the split date after adjustment")
    three = pd.DataFrame(
        {"X": [90.0, np.nan, 93.0, 31.2, 31.0], "Y": [5.0, 5.1, 5.2, 5.3, 5.4]},
        index=pd.bdate_range("2026-02-02", periods=5, name="date"),
    )
    result = as_frame(s.call("adjust_split", three, "X", "2026-02-05", 3), 'adjust_split(table, "X", "2026-02-05", 3)')
    want = three.copy()
    want["X"] = [30.0, np.nan, 31.0, 31.2, 31.0]
    same_frame(result, want, 'adjust_split(table, "X", "2026-02-05", 3) for a three-for-one split')


@check(
    "missing_summary: each ticker's missing closes and its longest gap",
    concept="ds.missing_data",
    feedback="`table.isna().sum()` counts the gaps in every column. The longest gap needs runs: flag the "
    "missing cells, number the runs with `(~flag).cumsum()`, and sum the flags within each run.",
)
def summary(s):
    result = as_frame(s.call("missing_summary", reference_table()), "missing_summary(table)")
    expect.equal(list(result.columns), ["missing", "longest_gap"], what="list(missing_summary(table).columns)")
    expect.equal(list(result.index), TICKERS, what="list(missing_summary(table).index)")
    expect.equal({t: int(v) for t, v in result["missing"].items()}, MISSING, what='missing_summary(table)["missing"]')
    longest = {t: (0 if MISSING[t] == 0 else 1) for t in TICKERS}
    expect.equal({t: int(v) for t, v in result["longest_gap"].items()}, longest, what='missing_summary(table)["longest_gap"]')
    expect.true(
        all(pd.api.types.is_integer_dtype(result[column]) for column in result.columns),
        "Both columns of `missing_summary(table)` should hold integers (counts of days).",
    )


@check(
    "missing_summary: a run of missing days is measured as one gap",
    category="edge",
    concept="ds.missing_data",
    feedback="Three missing days in a row are one gap of three, and they mean something different from three "
    "scattered missing days: a suspension or a broken feed rather than an odd lost row. The longest gap is "
    "the length of the longest run, not the number of missing cells.",
)
def summary_runs(s):
    index = pd.bdate_range("2026-04-01", periods=9, name="date")
    table = pd.DataFrame(
        {
            "RUN": [5.0, np.nan, np.nan, np.nan, 5.2, 5.1, np.nan, 5.0, 5.0],
            "SPREAD": [9.0, np.nan, 9.1, np.nan, 9.2, np.nan, 9.3, 9.3, 9.4],
            "FULL": [1.0, 1.1, 1.2, 1.1, 1.0, 1.1, 1.2, 1.3, 1.2],
        },
        index=index,
    )
    result = as_frame(s.call("missing_summary", table), "missing_summary(table)")
    expect.equal(list(result.index), ["FULL", "RUN", "SPREAD"], what="list(missing_summary(table).index)")
    expect.equal({t: int(v) for t, v in result["missing"].items()}, {"FULL": 0, "RUN": 4, "SPREAD": 3}, what='missing_summary(table)["missing"]')
    expect.equal(
        {t: int(v) for t, v in result["longest_gap"].items()},
        {"FULL": 0, "RUN": 3, "SPREAD": 1},
        what='missing_summary(table)["longest_gap"]',
    )


@check(
    "stale_to_missing: Highveld's five repeated closes become gaps; genuine unchanged closes stay",
    concept="ds.missing_data",
    feedback="A stale run is missing data dressed as data: the vendor repeated the last price instead of "
    "leaving the cell empty. Compare each close with the day before (`table.eq(table.shift())`), measure the "
    "runs of repeats, and blank only the cells in runs of at least `min_repeats`. The first close of the run "
    "is real and stays.",
)
def stale(s):
    table = reference_table()
    cleaned = s.call("stale_to_missing", table)
    same_frame(cleaned, reference_stale(table, 3), "stale_to_missing(table)")
    hvu = cleaned["HVU"]
    expect.true(
        all(pd.isna(hvu.loc[day]) for day in STALE_DATES) and float(hvu.loc["2026-06-25"]) == 337.07,
        "In `stale_to_missing(table)`, HVU should be missing from 26 June to 2 July 2026 and keep 337.07 on 25 June.",
    )


@check(
    "stale_to_missing uses min_repeats, and does not change its input",
    category="edge",
    concept="ds.missing_data",
    feedback="`min_repeats` is the line between the market and the feed. With `min_repeats=2`, a run of two "
    "repeats (three identical closes) is also treated as stale. Use the argument, and blank cells in a copy "
    "(`table.mask(...)` returns a new table).",
)
def stale_threshold(s):
    table = reference_table()
    cleaned = as_frame(call_unchanged(s, "stale_to_missing", table, 2), "stale_to_missing(table, 2)")
    same_frame(cleaned, reference_stale(table, 2), "stale_to_missing(table, 2)")


@check(
    "fill_gaps: at most `limit` days filled after a real close, and every filled cell on the audit",
    concept="ds.imputation",
    feedback="`ffill(limit=2)` carries the last close into at most two missing days after it; a longer gap "
    "keeps its remaining days empty. The audit is the cells that were missing before and are not after: "
    "`table.isna() & filled.notna()`. Keep `filled` where that is true and `stack()` it into rows of date, "
    "ticker and close.",
)
def fills(s):
    table = reference_stale(reference_table(), 3)
    result = s.call("fill_gaps", table)
    if not (isinstance(result, tuple) and len(result) == 2):
        raise CheckFailed(f"`fill_gaps(table)` should return a tuple `(filled, audit)`, but it returned a {type(result).__name__}.")
    filled, audit = result
    expected_filled, expected_audit = reference_fill(table, 2)
    same_frame(filled, expected_filled, "fill_gaps(table)[0]")
    expect.equal(int(filled.isna().sum().sum()), 3, what="fill_gaps(table)[0].isna().sum().sum()")
    audit = as_frame(audit, "fill_gaps(table)[1]")
    expect.equal(list(audit.columns), ["date", "ticker", "close"], what="list(fill_gaps(table)[1].columns)")
    expect.equal(len(audit), 27, what="len(fill_gaps(table)[1])")
    expect.true(
        list(audit.index) == list(range(len(audit))),
        "The audit should have a fresh index 0, 1, 2, ... once it is sorted.",
    )
    got = list(zip(pd.to_datetime(audit["date"]), audit["ticker"], audit["close"].astype(float)))
    want = list(expected_audit.itertuples(index=False, name=None))
    for position, (mine, theirs) in enumerate(zip(got, want)):
        if mine[0] != theirs[0] or mine[1] != theirs[1] or abs(mine[2] - theirs[2]) > 1e-9:
            raise CheckFailed(
                f"Row {position} of the audit is ({label(mine[0])}, {mine[1]}, {mine[2]}); it should be "
                f"({label(theirs[0])}, {theirs[1]}, {theirs[2]}). Sort by date, then ticker."
            )


@check(
    "fill_gaps never fills backwards and respects the limit it is given",
    category="edge",
    concept="ds.imputation",
    feedback="Filling a gap from a later price uses information that did not exist on the day: a share "
    "with no close yet has no close to carry. Use `ffill`, never `bfill` or `interpolate`, and pass `limit` "
    "through rather than a fixed 2.",
)
def fill_edges(s):
    index = pd.bdate_range("2026-05-04", periods=7, name="date")
    table = pd.DataFrame(
        {"LATE": [np.nan, np.nan, 12.0, 12.4, 12.2, 12.6, 12.5], "LONG": [30.0, np.nan, np.nan, np.nan, 31.0, 31.2, 31.1]},
        index=index,
    )
    result = call_unchanged(s, "fill_gaps", table, 1)
    if not (isinstance(result, tuple) and len(result) == 2):
        raise CheckFailed("`fill_gaps(table, 1)` should return a tuple `(filled, audit)`.")
    filled, audit = result
    expected = table.copy()
    expected.loc[index[1], "LONG"] = 30.0
    same_frame(filled, expected, "fill_gaps(table, 1)[0]", hint="With limit 1, only the first day of a gap is filled.")
    expect.equal(len(as_frame(audit, "fill_gaps(table, 1)[1]")), 1, what="len(fill_gaps(table, 1)[1])")
