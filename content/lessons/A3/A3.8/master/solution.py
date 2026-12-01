import numpy as np
import pandas as pd


def load_closes(feed):
    """Closes from the vendor's long feed as a table: one row per date, in date order, one column per ticker."""
    return feed.pivot(index="date", columns="ticker", values="close").sort_index()


def adjust_splits(closes, splits):
    """A copy of `closes` in which every close dated before a split of its share is divided by the split's
    ratio. `splits` has the columns ticker, effective_date and ratio (new shares per old share). `closes`
    itself is not modified."""
    adjusted = closes.copy()                                  # defect 2: it adjusted the caller's table
    for ticker, day, ratio in zip(splits["ticker"], splits["effective_date"], splits["ratio"]):   # defect 1
        if ticker in adjusted.columns:
            before = adjusted.index < day
            adjusted.loc[before, ticker] = adjusted.loc[before, ticker] / ratio
    return adjusted


def fill_gaps(closes, limit=2):
    """Fill a missing close with the share's last earlier close, for at most `limit` days in a row."""
    return closes.ffill(limit=limit)


def quarter_returns(closes):
    """Each share's return over each calendar quarter, as a decimal: the quarter's last close divided by the
    previous quarter's last close, minus one. One row per quarter, labelled with the quarter's last calendar
    day. The first quarter has no previous quarter, so its returns are NaN."""
    last = closes.resample("QE").last()
    return last / last.shift(1) - 1                            # defect 3: it divided by the quarter's first close


def quarterly_report(closes, splits):
    """Quarterly returns of every share in a table of raw closes: adjusted for splits, short gaps filled."""
    adjusted = adjust_splits(closes, splits)
    filled = fill_gaps(adjusted)
    return quarter_returns(filled)


# Tobias's run for the pack.
feed = pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"])
splits = pd.read_csv("corporate_actions.csv", parse_dates=["effective_date"])
closes = load_closes(feed)
report = quarterly_report(closes, splits)
print(report.round(4))


# ---- tests on tables small enough to check with a pencil ------------------------------------------------

SPLIT = pd.DataFrame({"ticker": ["NGB"], "effective_date": pd.to_datetime(["2026-05-18"]), "ratio": [2.0]})
NO_SPLITS = pd.DataFrame({"ticker": [], "effective_date": pd.to_datetime([]), "ratio": []})


def table(days, columns):
    return pd.DataFrame(columns, index=pd.DatetimeIndex(pd.to_datetime(days), name="date"), dtype="float64")


def split_closes():
    """Northgate splits 2-for-1 on 18 May, a day with a close of its own; Juniper does not split."""
    return table(
        ["2026-05-14", "2026-05-15", "2026-05-18", "2026-05-19"],
        {"NGB": [440.0, 418.0, 209.0, 211.09], "JNF": [130.0, 131.0, 132.0, 133.0]},
    )


def test_load_closes_puts_dates_in_order():
    feed = pd.DataFrame(
        {
            "date": pd.to_datetime(["2026-05-15", "2026-05-14", "2026-05-15", "2026-05-14"]),
            "ticker": ["NGB", "NGB", "JNF", "JNF"],
            "close": [418.0, 440.0, 131.0, 130.0],
            "volume": [1, 1, 1, 1],
        }
    )
    expected = table(["2026-05-14", "2026-05-15"], {"JNF": [130.0, 131.0], "NGB": [440.0, 418.0]})
    expected.columns.name = "ticker"
    pd.testing.assert_frame_equal(load_closes(feed), expected)


def test_adjust_splits_reads_the_calendar_and_divides_earlier_closes_only():
    # regression test for defect 1 (the calendar's column is effective_date) and the split-day boundary
    expected = table(
        ["2026-05-14", "2026-05-15", "2026-05-18", "2026-05-19"],
        {"NGB": [220.0, 209.0, 209.0, 211.09], "JNF": [130.0, 131.0, 132.0, 133.0]},
    )
    pd.testing.assert_frame_equal(adjust_splits(split_closes(), SPLIT), expected)


def test_adjust_splits_leaves_the_table_it_is_given_alone():
    # regression test for defect 2
    closes = split_closes()
    before = closes.copy()
    adjust_splits(closes, SPLIT)
    pd.testing.assert_frame_equal(closes, before)


def quarter_closes():
    """Two quarters of Northgate, with its 2-for-1 split on 18 May inside the second."""
    return table(
        ["2026-03-30", "2026-03-31", "2026-05-15", "2026-05-18", "2026-06-30"],
        {"NGB": [420.0, 440.0, 418.0, 209.0, 231.0]},
    )


def test_the_report_gives_the_same_answer_twice_on_the_same_table():
    closes = quarter_closes()
    first = quarterly_report(closes, SPLIT)
    second = quarterly_report(closes, SPLIT)
    pd.testing.assert_frame_equal(first, second)


def test_fill_gaps_stops_at_the_limit():
    days = ["2026-05-13", "2026-05-14", "2026-05-15", "2026-05-18", "2026-05-19"]
    closes = table(days, {"JNF": [130.0, np.nan, np.nan, np.nan, 134.0]})
    expected = table(days, {"JNF": [130.0, 130.0, 130.0, np.nan, 134.0]})
    pd.testing.assert_frame_equal(fill_gaps(closes), expected)


def test_quarter_return_runs_from_the_previous_quarter_end():
    # regression test for defect 3: 110 at the end of Q4 2025, 132 at the end of Q1, 105.6 at the end of Q2
    closes = table(
        ["2025-12-30", "2025-12-31", "2026-01-02", "2026-03-31", "2026-04-01", "2026-06-30"],
        {"NGB": [100.0, 110.0, 121.0, 132.0, 99.0, 105.6]},
    )
    expected = table(["2025-12-31", "2026-03-31", "2026-06-30"], {"NGB": [np.nan, 0.20, -0.20]})
    pd.testing.assert_frame_equal(quarter_returns(closes), expected, check_freq=False)


def test_the_report_restates_a_split_inside_a_quarter():
    report = quarterly_report(quarter_closes(), SPLIT)
    # Q1 ends at 440 / 2 = 220 in today's shares; Q2 ends at 231: 231 / 220 - 1 = 0.05, not -0.475
    np.testing.assert_allclose(report["NGB"].to_numpy(), [np.nan, 0.05])
