import numpy as np


def price_screen(dates, tickers, closes, start, end):
    """Rank tickers by their simple return between the first and last trading days of a date window.

    Returns (ranked, excluded). ranked is a list of (ticker, window_return, unusable_days), highest return
    first and ties in ticker order; excluded lists, in the order of tickers, those without a usable close
    on both the window's first and last day. A close is usable when it is a number above zero. Raises
    ValueError if no date falls in the window. closes is never modified.
    """
    days = np.array(dates)
    in_window = (days >= start) & (days <= end)  # ISO dates compare correctly as text
    if not in_window.any():
        raise ValueError(f"no prices between {start} and {end}")

    window = closes[in_window]  # a mask selects a copy, so nothing below can write into closes
    usable = window > 0  # False for NaN as well as for zero or negative prices
    unusable_days = (~usable).sum(axis=0)
    has_return = usable[0] & usable[-1]

    names = np.array(tickers)[has_return].tolist()
    returns = (window[-1, has_return] / window[0, has_return] - 1).tolist()
    counts = unusable_days[has_return].tolist()
    ranked = sorted(zip(names, returns, counts), key=lambda item: (-item[1], item[0]))
    excluded = np.array(tickers)[~has_return].tolist()
    return ranked, excluded
