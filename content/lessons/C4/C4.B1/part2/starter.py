# Part 1 (reference): the record.
import numpy as np
import pandas as pd


def record(returns, benchmark, risk_free):
    """The portfolio's and the benchmark's record, compound and arithmetic, on the dates all three share."""
    data = pd.concat([returns, benchmark, risk_free], axis=1).dropna()
    r, bench, f = (data.iloc[:, k].to_numpy(float) for k in range(3))
    n = len(r)
    total, benchmark_total = np.prod(1 + r) - 1, np.prod(1 + bench) - 1
    excess = r - f
    sharpe = excess.mean() / excess.std(ddof=1) * np.sqrt(252)
    return {
        "total_return": float(total), "benchmark_total_return": float(benchmark_total),
        "annual_geometric": float((1 + total) ** (252 / n) - 1),
        "benchmark_annual_geometric": float((1 + benchmark_total) ** (252 / n) - 1),
        "annual_arithmetic": float(252 * r.mean()), "benchmark_annual_arithmetic": float(252 * bench.mean()),
        "volatility": float(r.std(ddof=1) * np.sqrt(252)), "benchmark_volatility": float(bench.std(ddof=1) * np.sqrt(252)),
        "active_arithmetic": float(252 * (r - bench).mean()),
        "sharpe": float(sharpe), "sharpe_se": float(np.sqrt((252 + sharpe ** 2 / 2) / n)),
    }


def active_interval(returns, benchmark, block, resamples, level, rng):
    """Percentile interval for the annualised mean active return from a circular block bootstrap."""
    data = pd.concat([returns, benchmark], axis=1).dropna()
    active = (data.iloc[:, 0] - data.iloc[:, 1]).to_numpy(float)
    n = len(active)
    blocks = -(-n // block)
    starts = rng.integers(0, n, size=(resamples, blocks))
    positions = ((starts[:, :, None] + np.arange(block)) % n).reshape(resamples, blocks * block)[:, :n]
    means = 252 * active[positions].mean(axis=1)
    low, high = np.quantile(means, [(1 - level) / 2, (1 + level) / 2])
    return float(low), float(high)


# Part 2: market_split, factor_split, regime_correlation and effective_bets.
