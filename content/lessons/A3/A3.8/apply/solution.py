import numpy as np
import pandas as pd


# Dev's cleaning step, which every chart in the pack now goes through. Its defect is fixed below.
def prepare_closes(feed, splits, limit=2):
    """Turn the vendor's long feed into a table of split-adjusted closes, one column per share.

    feed    columns date (dates), ticker, close (float, may be missing) and volume
    splits  columns ticker, effective_date (dates) and ratio (new shares per old share)

    Returns a table indexed by date, in date order, with one column per ticker, in which:
      - every close of a share dated before one of its splits is divided by that split's ratio;
      - a missing close is filled with the share's last earlier close, for at most `limit` days in a row;
        a longer gap stays missing beyond `limit` days. A close is never filled from a later one.
    A date on which a share has no row at all counts as a missing close. Neither input is modified.
    """
    closes = feed.pivot(index="date", columns="ticker", values="close").sort_index()
    for ticker, day, ratio in zip(splits["ticker"], splits["effective_date"], splits["ratio"]):
        if ticker in closes.columns:
            before = closes.index < day        # was <=: the split-day close is already in post-split shares
            closes.loc[before, ticker] = closes.loc[before, ticker] / ratio
    return closes.ffill(limit=limit)


# Naledi's chart data.
feed = pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"])
splits = pd.read_csv("corporate_actions.csv", parse_dates=["effective_date"])
closes = prepare_closes(feed, splits)
print(closes.loc["2026-05-13":"2026-05-20", "NGB"])


# Hand-made fixtures: three trading days either side of a 2-for-1 split on Monday 18 May.
DAYS = pd.to_datetime(["2026-05-13", "2026-05-14", "2026-05-15", "2026-05-18", "2026-05-19", "2026-05-20"])
SPLITS = pd.DataFrame({"ticker": ["NGB"], "effective_date": pd.to_datetime(["2026-05-18"]), "ratio": [2.0]})
NO_SPLITS = pd.DataFrame({"ticker": [], "effective_date": pd.to_datetime([]), "ratio": []})


def long_feed(columns, days=DAYS):
    """A long feed, as the vendor sends it, from a dict of ticker -> closes. None means no row at all."""
    rows = []
    for ticker, closes in columns.items():
        for day, close in zip(days, closes):
            if close is not None:
                rows.append({"date": day, "ticker": ticker, "close": close, "volume": 1000})
    return pd.DataFrame(rows)


def wide(columns, days=DAYS):
    """The table prepare_closes should return, with the axis names pivot gives it."""
    table = pd.DataFrame(columns, index=pd.DatetimeIndex(days, name="date"), dtype="float64")
    table.columns.name = "ticker"
    return table


def test_split_divides_earlier_closes_only():
    feed = long_feed({"NGB": [400.0, 440.0, 418.0, 209.0, 211.09, 212.0], "JNF": [130.0, 131.0, 132.0, 133.0, 134.0, 135.0]})
    expected = wide({"JNF": [130.0, 131.0, 132.0, 133.0, 134.0, 135.0], "NGB": [200.0, 220.0, 209.0, 209.0, 211.09, 212.0]})
    pd.testing.assert_frame_equal(prepare_closes(feed, SPLITS), expected)


def test_a_short_gap_is_filled_from_the_day_before():
    # JNF has an empty close on the 14th and no row at all on the 15th; QLN trades every day
    feed = long_feed({"JNF": [130.0, np.nan, None, 133.0, 134.0, 135.0], "QLN": [104.0, 105.0, 106.0, 107.0, 108.0, 109.0]})
    expected = wide({"JNF": [130.0, 130.0, 130.0, 133.0, 134.0, 135.0], "QLN": [104.0, 105.0, 106.0, 107.0, 108.0, 109.0]})
    pd.testing.assert_frame_equal(prepare_closes(feed, NO_SPLITS), expected)


def test_a_long_gap_stays_missing_after_the_limit():
    feed = long_feed({"JNF": [130.0, np.nan, np.nan, np.nan, np.nan, 135.0]})
    expected = wide({"JNF": [130.0, 130.0, 130.0, np.nan, np.nan, 135.0]})
    pd.testing.assert_frame_equal(prepare_closes(feed, NO_SPLITS), expected)


def test_a_gap_on_the_split_day_is_filled_with_the_adjusted_close():
    # Northgate has no row on its split day; Juniper trades every day
    feed = long_feed({"NGB": [400.0, 440.0, 418.0, None, 211.09, 212.0], "JNF": [130.0, 131.0, 132.0, 133.0, 134.0, 135.0]})
    expected = wide({"JNF": [130.0, 131.0, 132.0, 133.0, 134.0, 135.0], "NGB": [200.0, 220.0, 209.0, 209.0, 211.09, 212.0]})
    pd.testing.assert_frame_equal(prepare_closes(feed, SPLITS), expected)


def test_a_missing_first_close_is_not_filled_from_a_later_one():
    feed = long_feed({"JNF": [np.nan, 131.0, 132.0, 133.0, 134.0, 135.0]})
    result = prepare_closes(feed, NO_SPLITS)
    assert np.isnan(result.loc["2026-05-13", "JNF"]), "nothing came before the first close, so it must stay missing"


def test_inputs_are_not_modified():
    feed = long_feed({"NGB": [400.0, 440.0, 418.0, 209.0, np.nan, 212.0]})
    feed_before, splits_before = feed.copy(), SPLITS.copy()
    prepare_closes(feed, SPLITS)
    pd.testing.assert_frame_equal(feed, feed_before)
    pd.testing.assert_frame_equal(SPLITS, splits_before)
