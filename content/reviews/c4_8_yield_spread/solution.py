import numpy as np


def spread(caps, signal, returns):
    """Value-weighted return of the top 30% on the signal minus that of the bottom 30%."""
    low, high = np.quantile(list(signal.values()), [0.3, 0.7])

    def leg(tickers):
        return sum(caps[t] * returns[t] for t in tickers) / sum(caps[t] for t in tickers)

    return leg([t for t in signal if signal[t] >= high]) - leg([t for t in signal if signal[t] <= low])
