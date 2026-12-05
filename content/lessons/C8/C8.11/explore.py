# Explore: selection is part of the experiment.
import math

import numpy as np
import pandas as pd
from scipy import stats

variations = pd.read_csv("founder_variations.csv", parse_dates=["date"]).set_index("date")
EULER = 0.5772156649015329


def max_sharpe_by_luck(n_strategies, n_periods, trials, rng, periods_per_year=12):
    """Mean best annualised Sharpe ratio among no-edge independent normal strategies."""
    best = np.empty(trials)
    for trial in range(trials):
        returns = rng.standard_normal((n_periods, n_strategies))
        best[trial] = (returns.mean(axis=0) / returns.std(axis=0, ddof=1)).max()
    return float(best.mean() * math.sqrt(periods_per_year))


def deflated_sharpe(best_returns, trial_sharpes):
    """Deflated Sharpe probability; all input Sharpe ratios are per period."""
    x, srs = np.asarray(best_returns, float), np.asarray(trial_sharpes, float)
    n, periods = len(srs), len(x)
    sr = x.mean() / x.std(ddof=1)
    sr0 = srs.std(ddof=1) * (
        (1 - EULER) * stats.norm.ppf(1 - 1 / n)
        + EULER * stats.norm.ppf(1 - 1 / (n * math.e))
    )
    skew, kurt = stats.skew(x), stats.kurtosis(x, fisher=False)
    z = (sr - sr0) * math.sqrt(periods - 1) / math.sqrt(
        1 - skew * sr + (kurt - 1) / 4 * sr**2
    )
    return float(stats.norm.cdf(z))


def walk_forward(table, train, test):
    """Choose on each trailing training window, then keep the next test returns."""
    ordered = table.sort_index()
    rows = []
    for start in range(0, len(ordered) - train - test + 1, test):
        scores = ordered.iloc[start:start + train].mean() / ordered.iloc[start:start + train].std(ddof=1)
        choice = int(np.nanargmax(scores.where(np.isfinite(scores)).to_numpy()))
        future = ordered.iloc[start + train:start + train + test, choice]
        rows.append(pd.DataFrame({"choice": choice, "return": future.to_numpy()}, index=future.index))
    return pd.concat(rows)


print(f"{len(variations)} months; thirty ways to define the same founder idea")
