"""From Tobias Harrow's research notebook, exported as a module. Correct, careful, and slow."""

import numpy as np


def drawdowns_loop(closes):
    """Every ticker's drawdown from its running peak on every day, worked out one price at a time.

    closes is a (days, tickers) array. The result has the same shape: 0.0 on a day that sets a new high,
    negative otherwise, as a decimal.
    """
    days, names = closes.shape
    result = np.zeros((days, names))
    for j in range(names):
        peak = closes[0, j]
        for t in range(days):
            price = closes[t, j]
            if price > peak:
                peak = price
            result[t, j] = price / peak - 1
    return result
