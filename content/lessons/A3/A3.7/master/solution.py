import numpy as np
import pandas as pd

FLAG_SIZE = 0.25          # a move beyond 25% either way needs a verdict
FLAG_SCORE = 10.0         # so does a move more than 10 robust standard deviations from the share's median
SPLIT_TOLERANCE = 0.03    # close / previous close x ratio must be within 3% of 1
REVERSAL_TOLERANCE = 0.10 # the next close must come back within 10% of the close before the move
STALE_RUN = 4             # identical closes in a row that mean the feed has stopped

COLUMNS = ["date", "ticker", "verdict", "move", "reason"]


def share_closes(prices):
    """Yield (ticker, dates, closes) for each share: available closes only, in date order."""
    available = prices.dropna(subset=["close"]).sort_values("date", kind="stable")
    for ticker, rows in available.groupby("ticker", sort=True):
        yield ticker, list(rows["date"]), rows["close"].to_numpy(dtype="float64")


def split_ratio(actions, ticker, day):
    """The ratio of a corporate action for this share effective on this day, or None."""
    match = actions[(actions["ticker"] == ticker) & (pd.to_datetime(actions["effective_date"]) == day)]
    return float(match["ratio"].iloc[0]) if len(match) else None


def stale_runs(dates, closes):
    """(first repeated position, end position) of every run of at least STALE_RUN identical closes."""
    runs, start = [], 0
    for i in range(1, len(closes) + 1):
        if i == len(closes) or closes[i] != closes[start]:
            if i - start >= STALE_RUN:
                runs.append((start + 1, i))
            start = i
    return runs


def review_feed(prices, actions):
    """One row per finding (date, ticker, verdict, move, reason), sorted by date then ticker.

    Verdicts: "split" (a move matching a corporate action on its effective date), "error" (a single bad close
    that the next close takes back), "event" (a flagged move that cannot be shown to be wrong) and "stale"
    (a run of at least four identical closes, reported on its first repeated close).
    """
    findings = []
    for ticker, dates, closes in share_closes(prices):
        if len(closes) < 2:
            continue
        moves = closes[1:] / closes[:-1] - 1
        centre = np.median(moves)
        spread = 1.4826 * np.median(np.abs(moves - centre))
        skip = False
        for i in range(1, len(closes)):
            move = closes[i] / closes[i - 1] - 1
            if skip:                      # the move out of a bad close belongs to the same error
                skip = False
                continue
            if abs(move) <= FLAG_SIZE and abs(move - centre) <= FLAG_SCORE * spread:
                continue
            before, after = closes[i - 1], (closes[i + 1] if i + 1 < len(closes) else None)
            ratio = split_ratio(actions, ticker, dates[i])
            if ratio is not None and abs(closes[i] / before * ratio - 1) <= SPLIT_TOLERANCE:
                verdict = "split"
                reason = (
                    f"{closes[i]:.2f} against {before:.2f} the day before is a ratio of {closes[i] / before:.4f}, "
                    f"which matches the corporate action of {ratio:g} new shares per old share effective that day"
                )
            elif (
                after is not None
                and abs(after / before - 1) <= REVERSAL_TOLERANCE
                and abs(after - before) < abs(after - closes[i])
            ):
                verdict, skip = "error", True
                reason = (
                    f"{closes[i]:.2f} is a move of {move:+.2%} from {before:.2f}, and the next close, {after:.2f}, "
                    f"is back within 10% of {before:.2f} and nearer to it than to {closes[i]:.2f}: a single bad price"
                )
            else:
                verdict = "event"
                confirmation = f"the next close, {after:.2f}, does not take it back" if after is not None else "there is no next close yet to take it back"
                reason = f"a move of {move:+.2%} from {before:.2f} to {closes[i]:.2f}, and {confirmation}"
            findings.append((dates[i], ticker, verdict, float(move), reason))
        for first, end in stale_runs(dates, closes):
            reason = (
                f"{end - first + 1} identical closes of {closes[first]:.2f} in a row, from "
                f"{dates[first - 1]:%Y-%m-%d} to {dates[end - 1]:%Y-%m-%d}"
            )
            findings.append((dates[first], ticker, "stale", 0.0, reason))
    review = pd.DataFrame(findings, columns=COLUMNS)
    review["date"] = pd.to_datetime(review["date"])
    return review.sort_values(["date", "ticker"], kind="stable").reset_index(drop=True)


def repair_feed(prices, actions):
    """A repaired copy of the feed: same rows, order, columns and dtypes.

    Errors and the repeats of a stale run become missing; closes before a split are divided by its ratio
    and volumes multiplied by it; events are left exactly as they were.
    """
    repaired = prices.copy()
    review = review_feed(prices, actions)
    for finding in review.itertuples(index=False):
        share = repaired["ticker"] == finding.ticker
        if finding.verdict == "error":
            repaired.loc[share & (repaired["date"] == finding.date), "close"] = np.nan
        elif finding.verdict == "split":
            ratio = split_ratio(actions, finding.ticker, finding.date)
            earlier = share & (repaired["date"] < finding.date)
            repaired.loc[earlier, "close"] = repaired.loc[earlier, "close"] / ratio
            repaired.loc[earlier, "volume"] = (repaired.loc[earlier, "volume"] * ratio).round().astype("int64")
    for ticker, dates, closes in share_closes(prices):
        for first, end in stale_runs(dates, closes):
            repeated = (repaired["ticker"] == ticker) & repaired["date"].isin(dates[first:end])
            repaired.loc[repeated, "close"] = np.nan
    return repaired


feed = pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"])
actions = pd.read_csv("corporate_actions.csv", parse_dates=["effective_date"])
november = pd.read_csv("vendor_feed_2026-11.csv", parse_dates=["date"])

print(review_feed(feed, actions).to_string())
print(review_feed(november, actions).to_string())
