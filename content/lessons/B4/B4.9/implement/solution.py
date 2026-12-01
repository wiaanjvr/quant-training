import numpy as np
import pandas as pd


def bootstrap(x, statistic, n_boot, rng):
    """The statistic of n_boot resamples of x drawn with replacement: one (n_boot, n) array, one value per row."""
    x = np.asarray(x, dtype=float)
    positions = rng.integers(0, len(x), size=(n_boot, len(x)))
    return statistic(x[positions])


def block_bootstrap(x, statistic, block, n_boot, rng):
    """Circular block bootstrap: ceil(n / block) wrapped blocks per resample, cut to n values."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    k = -(-n // block)
    starts = rng.integers(0, n, size=(n_boot, k))
    positions = ((starts[:, :, None] + np.arange(block)) % n).reshape(n_boot, k * block)[:, :n]
    return statistic(x[positions])


def percentile_interval(values, level=0.95):
    """The middle `level` of the bootstrap values."""
    low, high = np.quantile(values, [(1 - level) / 2, (1 + level) / 2])
    return float(low), float(high)


funds = pd.read_csv("fund_prices.csv", parse_dates=["date"])
r = funds[funds["fund_id"] == "HAEF"].set_index("date")["nav"].pct_change().dropna().to_numpy()
means = bootstrap(r, lambda a: a.mean(axis=1), 5_000, np.random.default_rng(20261201))
low, high = percentile_interval(means)
print(f"bootstrap se {means.std():.6f}, formula {r.std(ddof=1) / np.sqrt(len(r)):.6f}; "
      f"95% interval for the annual mean ({252 * low:.3f}, {252 * high:.3f})")
