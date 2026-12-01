import numpy as np
import pandas as pd


def rolling_scores(returns, window=20, min_periods=15):
    """Each return scored against the median and interquartile range of the share's previous `window` returns."""
    previous = returns.shift(1).rolling(window, min_periods=min_periods)
    centre = previous.median()
    spread = (previous.quantile(0.75) - previous.quantile(0.25)) / 1.349
    return (returns - centre) / spread


def stale_closes(closes, min_run=4):
    """True where a close repeats the one before it inside a run of at least `min_run` identical closes."""
    marks = {}
    for ticker in closes.columns:
        column = closes[ticker]
        repeat = column.eq(column.shift(1))         # a missing close never equals anything
        run = (~repeat).cumsum()                    # every close that is not a repeat starts a new run
        length = run.map(run.value_counts())        # how many closes are in this close's run
        marks[ticker] = repeat & (length >= min_run)
    return pd.DataFrame(marks, index=closes.index, columns=closes.columns)


def morning_flags(closes, threshold=12.0):
    """One row per flag (date, ticker, check), sorted by date, ticker and check."""
    returns = closes / closes.shift(1) - 1
    masks = {
        "move": rolling_scores(returns).abs() > threshold,
        "stale": stale_closes(closes),
    }
    found = []
    for check, mask in masks.items():
        hits = mask.stack()
        hits = hits[hits]
        found.append(
            pd.DataFrame(
                {
                    "date": hits.index.get_level_values(0),
                    "ticker": hits.index.get_level_values(1),
                    "check": check,
                }
            )
        )
    flags = pd.concat(found, ignore_index=True)
    return flags.sort_values(["date", "ticker", "check"]).reset_index(drop=True)


# Run your price check on the feed here.
feed = pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"])
closes = feed.pivot(index="date", columns="ticker", values="close")
print(morning_flags(closes).to_string())
