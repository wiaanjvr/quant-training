import csv


class CloseHistory:
    """A file of daily closes that can be looped over any number of times.

    Each loop reads the file lazily from the top and yields (date as text, close as a float).
    """

    def __init__(self, path):
        self.path = path

    def __iter__(self):
        with open(self.path, newline="") as handle:
            for row in csv.DictReader(handle):
                yield row["date"], float(row["close"])


def merge_closes(primary, backup):
    """Yield one (date, close) per date from two date-ordered feeds, preferring the primary's close.

    At most one unread pair is held from each feed.
    """
    primary_feed, backup_feed = iter(primary), iter(backup)
    ours = next(primary_feed, None)
    theirs = next(backup_feed, None)
    while ours is not None or theirs is not None:
        if theirs is None or (ours is not None and ours[0] <= theirs[0]):
            if theirs is not None and theirs[0] == ours[0]:
                theirs = next(backup_feed, None)    # same date: the primary's close wins
            yield ours
            ours = next(primary_feed, None)
        else:
            yield theirs
            theirs = next(backup_feed, None)


def drawdowns(closes):
    """Yield (date, drawdown) for each close: its fall from the highest close so far, as a decimal at or below 0."""
    peak = None
    for date, close in closes:
        if peak is None or close > peak:
            peak = close
        yield date, close / peak - 1


def breaches(closes, limit):
    """Yield (date, drawdown) for the days whose close is `limit` (a positive decimal) or more below the peak."""
    for date, drawdown in drawdowns(closes):
        if drawdown <= -limit:
            yield date, drawdown
