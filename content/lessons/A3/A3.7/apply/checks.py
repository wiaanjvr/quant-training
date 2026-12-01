import numpy as np
import pandas as pd
from qcheck import CheckFailed, check, expect, short


def feed_closes():
    feed = pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"])
    return feed.pivot(index="date", columns="ticker", values="close")


def table(columns, start="2026-08-03"):
    """A hand-made wide table on business days."""
    length = len(next(iter(columns.values())))
    frame = pd.DataFrame(columns, index=pd.bdate_range(start, periods=length), dtype="float64")
    frame.index.name = "date"
    frame.columns.name = "ticker"
    return frame


def reference_scores(returns, window, min_periods):
    """An independent loop: each return against the previous `window` rows of its own column."""
    values = returns.to_numpy(dtype="float64")
    out = np.full(values.shape, np.nan)
    for j in range(values.shape[1]):
        for i in range(values.shape[0]):
            previous = values[max(0, i - window):i, j]
            previous = previous[~np.isnan(previous)]
            if len(previous) >= min_periods and not np.isnan(values[i, j]):
                q1, q3 = np.quantile(previous, [0.25, 0.75])
                out[i, j] = (values[i, j] - np.median(previous)) / ((q3 - q1) / 1.349)
    return out


def reference_stale(closes, min_run):
    values = closes.to_numpy(dtype="float64")
    out = np.zeros(values.shape, dtype=bool)
    for j in range(values.shape[1]):
        start = 0
        for i in range(1, len(values) + 1):
            if i == len(values) or not values[i, j] == values[start, j]:
                if i - start >= min_run and not np.isnan(values[start, j]):
                    out[start + 1:i, j] = True
                start = i
    return out


def shaped_like(s, name, frame, what, *args):
    result = s.call(name, frame, *args)
    expect.true(
        isinstance(result, pd.DataFrame),
        f"`{what}` should return a DataFrame shaped like its input, but it returned {short(result)} "
        f"({type(result).__name__}).",
    )
    expect.true(
        result.index.equals(frame.index) and list(result.columns) == list(frame.columns),
        f"`{what}` should keep the dates as rows and the tickers as columns, in the same order as the table "
        f"it was given. It returned a table of shape {result.shape} for an input of shape {frame.shape}.",
    )
    return result


def expect_table(actual, expected, what, tol=1e-9):
    got = actual.to_numpy(dtype="float64")
    for i, j in zip(*np.where(~(np.isnan(got) & np.isnan(expected)))):
        label = f"{what} for {actual.columns[j]} on {actual.index[i].date()}"
        if np.isnan(expected[i, j]):
            raise CheckFailed(f"`{label}` should be missing (NaN), but it is {got[i, j]!r}.")
        expect.close(float(got[i, j]), float(expected[i, j]), tol=tol, what=label)


def flags_as_rows(result, what):
    expect.true(isinstance(result, pd.DataFrame), f"`{what}` should return a DataFrame, but it returned {short(result)}.")
    expect.equal(list(result.columns), ["date", "ticker", "check"], what=f"list({what}.columns)")
    expect.true(
        list(result.index) == list(range(len(result))),
        f"`{what}` should have a fresh index 0, 1, 2, ... after sorting. Use `reset_index(drop=True)`.",
    )
    return [(pd.Timestamp(d).strftime("%Y-%m-%d"), t, c) for d, t, c in zip(result["date"], result["ticker"], result["check"])]


def expect_rows(actual, expected, what):
    """Compare lists of (date, ticker, check) rows and say what is missing, extra or out of order."""
    if actual == expected:
        return
    if sorted(actual) == sorted(expected):
        raise CheckFailed(f"`{what}` holds the right flags in the wrong order. Sort by date, then ticker, then check.")
    missing = [row for row in expected if row not in actual]
    extra = [row for row in actual if row not in expected]
    parts = []
    if missing:
        parts.append(f"missing {len(missing)}, for example {short(missing[:3])}")
    if extra:
        parts.append(f"{len(extra)} that should not be there, for example {short(extra[:3])}")
    raise CheckFailed(f"`{what}` has {len(actual)} rows where {len(expected)} are expected: " + "; ".join(parts) + ".")


def reference_flags(closes, threshold):
    returns = closes / closes.shift(1) - 1
    scores = reference_scores(returns, 20, 15)
    stale = reference_stale(closes, 4)
    rows = []
    for i, day in enumerate(closes.index):
        for j, ticker in enumerate(closes.columns):
            if not np.isnan(scores[i, j]) and abs(scores[i, j]) > threshold:
                rows.append((day.strftime("%Y-%m-%d"), ticker, "move"))
            if stale[i, j]:
                rows.append((day.strftime("%Y-%m-%d"), ticker, "stale"))
    return sorted(rows)


@check(
    "rolling_scores: each return against the median and interquartile range of the returns before it",
    concept="ds.pandas_rolling",
    feedback="The yardstick for a day is built from the `window` rows before it: shift the returns down by one "
    "row, then take `.rolling(window, min_periods=min_periods)` and its `.median()` and `.quantile(0.25)` and "
    "`.quantile(0.75)`. The spread is (Q3 - Q1) / 1.349.",
)
def scores_by_hand(s):
    returns = table(
        {
            "HVU": [0.004, -0.006, 0.010, 0.002, -0.003, 0.007, -0.012, 0.005, 0.001, -0.004],
            "QLN": [0.012, 0.020, -0.015, 0.008, -0.022, 0.030, 0.004, -0.010, 0.016, -0.007],
        }
    )
    result = shaped_like(s, "rolling_scores", returns, "rolling_scores(returns, 4, 3)", 4, 3)
    expect_table(result, reference_scores(returns, 4, 3), "rolling_scores(returns, 4, 3)")


@check(
    "rolling_scores: a day is never part of its own yardstick",
    concept="ds.outlier_rules",
    feedback="If today's return is inside the window that judges it, a large move widens its own spread and "
    "shifts its own median, which is exactly the masking the z-score suffers from. `returns.shift(1)` before "
    "`.rolling(...)` makes the window end yesterday.",
)
def not_its_own_yardstick(s):
    returns = table({"SBT": [0.010, -0.010, 0.020, -0.020, 0.005, -0.005, 0.40]})
    result = shaped_like(s, "rolling_scores", returns, "rolling_scores(returns, 6, 6)", 6, 6)
    expected = reference_scores(returns, 6, 6)
    expect.close(
        result["SBT"].iloc[-1],
        float(expected[-1, 0]),
        tol=1e-9,
        what="rolling_scores(returns, 6, 6) on the day of the +40% move",
    )


@check(
    "rolling_scores: no score until min_periods earlier returns exist, and missing returns are skipped",
    category="edge",
    concept="ds.missing_data",
    feedback="`min_periods` counts the returns actually present in the window: a missing return is not a "
    "return of zero. The first rows, and the day straight after a long gap, have no yardstick yet and must "
    "stay missing; a missing return itself has no score.",
)
def min_periods(s):
    returns = table(
        {
            "GRB": [0.010, np.nan, -0.008, 0.004, np.nan, np.nan, 0.012, -0.006, 0.003, 0.020, -0.011],
            "QWL": [np.nan, 0.005, -0.004, 0.009, -0.013, 0.006, 0.002, np.nan, -0.007, 0.011, 0.001],
        }
    )
    result = shaped_like(s, "rolling_scores", returns, "rolling_scores(returns, 5, 3)", 5, 3)
    expect_table(result, reference_scores(returns, 5, 3), "rolling_scores(returns, 5, 3)")


@check(
    "On the feed, both legs of each keying error and Amberley's September fall score beyond 12",
    concept="ds.outlier_rules",
    feedback="On the real feed every score must follow the definition, including the days next to missing "
    "closes. Against the twenty days before it, the fall out of SBT's 677.90 is enormous: the bad day sits in "
    "the window, but the median and the interquartile range ignore it. Amberley's -10.7% on 2026-09-02 scores "
    "only -5.7 against the whole year, which included a stormy December, and about -18 against a calm August.",
)
def feed_scores(s):
    closes = feed_closes()
    returns = closes / closes.shift(1) - 1
    result = shaped_like(s, "rolling_scores", returns, "rolling_scores(returns)")
    expected = reference_scores(returns, 20, 15)
    expect_table(result, expected, "rolling_scores(returns)", tol=1e-6)
    for day, ticker in [("2025-12-12", "SBT"), ("2026-03-19", "AMM"), ("2026-09-02", "AMM")]:
        expect.true(abs(result.loc[day, ticker]) > 12, f"The {ticker} return on {day} should score beyond 12.")


@check(
    "stale_closes: the repeats in a run of identical closes, never the run's first close",
    category="edge",
    concept="ds.robust_summaries",
    feedback="A close is stale when it equals the close on the row before and its run of identical closes is "
    "at least `min_run` long. The first close of the run was a real price. A run of three is too short. A "
    "missing close is never stale, and it ends a run: `closes.eq(closes.shift(1))` is False next to a NaN.",
)
def stale_by_hand(s):
    closes = table(
        {
            "HVU": [337.07, 337.07, 337.07, 337.07, 337.07, 335.11, 336.30, 336.30, 336.30, 338.00, 338.00],
            "QWL": [7.95, 7.95, np.nan, 7.95, 7.95, 7.95, 7.99, 8.02, 8.02, 8.02, 8.02],
        }
    )
    result = shaped_like(s, "stale_closes", closes, "stale_closes(closes)")
    expected = reference_stale(closes, 4)
    for i, j in zip(*np.where(result.to_numpy() != expected)):
        day, ticker, should = closes.index[i].date(), closes.columns[j], bool(expected[i, j])
        raise CheckFailed(
            f"`stale_closes(closes)` for {ticker} on {day} should be {should} (closes: "
            f"{closes[ticker].tolist()}), but it is {bool(result.iloc[i, j])}."
        )
    expect.true(
        all(dtype == bool for dtype in result.dtypes),
        "`stale_closes` should return a table of True and False (dtype bool), with no missing values.",
    )


@check(
    "stale_closes on the feed: Highveld's five repeated closes in June and July, and nothing else",
    concept="ds.outlier_rules",
    feedback="Highveld Utilities closed at 337.07 on 2026-06-25 and repeated it on the next five days while "
    "its shares traded normally. The longest genuine run anywhere in the feed is three identical closes, which "
    "a run length of four leaves alone.",
)
def stale_on_feed(s):
    closes = feed_closes()
    result = shaped_like(s, "stale_closes", closes, "stale_closes(closes)")
    marked = [(day.strftime("%Y-%m-%d"), ticker) for (day, ticker), value in result.stack().items() if value]
    expect.equal(
        marked,
        [("2026-06-26", "HVU"), ("2026-06-29", "HVU"), ("2026-06-30", "HVU"), ("2026-07-01", "HVU"), ("2026-07-02", "HVU")],
        what="the (date, ticker) pairs marked stale",
    )


@check(
    "morning_flags on the feed: every move and every stale close a person must look at, in date order",
    concept="ds.outlier_rules",
    feedback="Thirteen flags: the move into and out of each of SBT's, AMM's and PNF's bad prices, Northgate's "
    "split, Amberley's September fall, and Highveld's five frozen closes. Returns are `closes / closes.shift(1) "
    "- 1`; a move is flagged when the absolute rolling score is above the threshold.",
)
def flags_on_feed(s):
    closes = feed_closes()
    rows = flags_as_rows(s.call("morning_flags", closes), "morning_flags(closes)")
    expect_rows(rows, reference_flags(closes, 12.0), "morning_flags(closes)")


@check(
    "morning_flags honours its threshold",
    category="edge",
    concept="ds.outlier_rules",
    feedback="`threshold` is a parameter: compare the absolute scores with the value passed in, not with 12. At "
    "8, a few more genuine moves of a stormy December and a turbulent June join the list.",
)
def flags_threshold(s):
    closes = feed_closes()
    rows = flags_as_rows(s.call("morning_flags", closes, 8.0), "morning_flags(closes, 8.0)")
    moves = [row for row in rows if row[2] == "move"]
    expected = [row for row in reference_flags(closes, 8.0) if row[2] == "move"]
    expect_rows(moves, expected, 'the "move" rows of morning_flags(closes, 8.0)')


@check(
    "The tables you are given are not changed",
    category="quality",
    concept="ds.missing_data",
    feedback="The feed is evidence and other checks run on it after yours. `shift`, `rolling`, `eq` and "
    "arithmetic all build new tables; assigning into the one you were given does not.",
)
def untouched(s):
    closes = feed_closes()
    returns = closes / closes.shift(1) - 1
    for name, frame in [("rolling_scores", returns), ("stale_closes", closes), ("morning_flags", closes)]:
        before = frame.copy()
        try:
            s.fn(name)(frame)
        except Exception as exc:  # noqa: BLE001
            raise CheckFailed(f"`{name}(...)` raised {type(exc).__name__}: {exc}") from None
        expect.true(frame.equals(before), f"`{name}` changed the table it was given.")
