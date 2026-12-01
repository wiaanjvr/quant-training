import numpy as np


def funding_grid(grant, returns, growths):
    """Amount needed today for a perpetual grant: rows are returns, columns growth rates.

    grant / (r - g) for every pair; NaN where the return is not above growth, since no amount is enough.
    """
    rate = np.asarray(returns, dtype=float)[:, None]
    growth = np.asarray(growths, dtype=float)[None, :]
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(rate > growth, grant / (rate - growth), np.nan)


print(funding_grid(250_000, [0.05, 0.06], [0.02, 0.03, 0.04]).round(0))
