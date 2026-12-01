import numpy as np
import pandas as pd


def block_bootstrap(x, statistic, block, n_boot, rng):
    """Circular block bootstrap: ceil(n / block) wrapped blocks per resample, cut to n values."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    k = -(-n // block)
    starts = rng.integers(0, n, size=(n_boot, k))
    positions = ((starts[:, :, None] + np.arange(block)) % n).reshape(n_boot, k * block)[:, :n]
    return statistic(x[positions])


def max_drawdowns(returns):
    """Worst drawdown of each row's path, starting from a value of 1 before the first return."""
    returns = np.asarray(returns, dtype=float)
    values = np.concatenate([np.ones((returns.shape[0], 1)), np.cumprod(1 + returns, axis=1)], axis=1)
    return (values / np.maximum.accumulate(values, axis=1) - 1).min(axis=1)


def drawdown_range(returns, block, n_boot, level, rng):
    """The observed worst drawdown and the distribution of block-resampled ones."""
    worst = block_bootstrap(returns, max_drawdowns, block, n_boot, rng)
    low, high = np.quantile(worst, [(1 - level) / 2, (1 + level) / 2])
    return {"observed": float(max_drawdowns(np.asarray(returns, dtype=float)[None, :])[0]),
            "median": float(np.median(worst)), "low": float(low), "high": float(high),
            "share_beyond_30": float((worst <= -0.30).mean())}


funds = pd.read_csv("fund_prices.csv", parse_dates=["date"])
r = funds[funds["fund_id"] == "HAEF"].set_index("date")["nav"].pct_change().dropna().to_numpy()
for block in (1, 21):
    result = drawdown_range(r, block, 5_000, 0.90, np.random.default_rng(20261201))
    print(f"block {block:>2}:", {key: round(value, 4) for key, value in result.items()})
