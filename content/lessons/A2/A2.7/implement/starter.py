def read_ticks(path):
    """Yield one dict per trade in the vendor file: timestamp and ticker as text, price as a float, size as an int."""
    ...


def only_ticker(ticks, ticker):
    """Yield, in order, the ticks whose ticker is `ticker`."""
    ...


def first_ticks(ticks, count):
    """Return a list of the first `count` ticks, taking no more than `count` from the stream."""
    ...


def vwap(ticks):
    """Return the volume-weighted average price in price units, or None if no shares traded."""
    ...


# Scratch area: when the functions work, answer Naledi's question for HLX from ticks_sample.csv.
