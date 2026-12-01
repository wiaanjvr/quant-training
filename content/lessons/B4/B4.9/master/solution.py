import numpy as np
import pandas as pd


def paired_interval(a, b, statistic, block, n_boot, level, rng):
    """Percentile interval from a circular block bootstrap that resamples the same days of a and b together."""
    first = np.asarray(a, dtype=float)
    second = np.asarray(b, dtype=float)
    n = len(first)
    k = -(-n // block)
    starts = rng.integers(0, n, size=(n_boot, k))
    positions = ((starts[:, :, None] + np.arange(block)) % n).reshape(n_boot, k * block)[:, :n]
    values = statistic(first[positions], second[positions])
    low, high = np.quantile(values, [(1 - level) / 2, (1 + level) / 2])
    return float(low), float(high)


def max_drawdowns(returns):
    """Worst drawdown of each row's path, starting from 1."""
    values = np.concatenate([np.ones((returns.shape[0], 1)), np.cumprod(1 + returns, axis=1)], axis=1)
    return (values / np.maximum.accumulate(values, axis=1) - 1).min(axis=1)


def drawdown_gap(A, B):
    return max_drawdowns(A) - max_drawdowns(B)


navs = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
pair = pd.concat([navs["HAEF"].pct_change(), index.pct_change()], axis=1).dropna()
fund, market = pair.iloc[:, 0].to_numpy(), pair.iloc[:, 1].to_numpy()

low, high = paired_interval(fund, market, drawdown_gap, 21, 5_000, 0.90, np.random.default_rng(20261201))
FINDINGS = {
    "observed_difference": float(drawdown_gap(fund[None, :], market[None, :])[0]),
    "low": low,
    "high": high,
    "worse_than_index": high < 0,
    "caveat": "Three years hold one bear market, and resampling them cannot produce a crisis they did not contain; "
              "the interval says the data cannot tell the two drawdowns apart, not that they are equal.",
}
print(FINDINGS)
