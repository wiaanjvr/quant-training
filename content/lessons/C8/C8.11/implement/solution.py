import math

import numpy as np
import pandas as pd
from scipy import stats

EULER = 0.5772156649015329


def max_sharpe_by_luck(n_strategies, n_periods, trials, rng, periods_per_year=12):
    """Mean best annualised Sharpe among independent no-edge strategies."""
    if n_strategies < 1 or n_periods < 2 or trials < 1 or periods_per_year <= 0:
        raise ValueError("Positive strategy and trial counts need at least two return periods.")
    best = np.empty(trials)
    for trial in range(trials):
        returns = rng.standard_normal((n_periods, n_strategies))
        sharpe = returns.mean(axis=0) / returns.std(axis=0, ddof=1)
        best[trial] = sharpe.max()
    return float(best.mean() * math.sqrt(periods_per_year))


def deflated_sharpe(best_returns, trial_sharpes):
    """Deflated Sharpe ratio with every input Sharpe stated per period."""
    x = np.asarray(best_returns, dtype=float)
    sharpes = np.asarray(trial_sharpes, dtype=float)
    if len(x) < 2 or len(sharpes) < 2:
        raise ValueError("The selected record and the search both need at least two observations.")
    n, periods = len(sharpes), len(x)
    if x.std(ddof=1) == 0 or not np.isfinite(sharpes).all():
        raise ValueError("Sharpe ratios require a varying return history and a finite search.")
    sr = x.mean() / x.std(ddof=1)
    sr0 = sharpes.std(ddof=1) * (
        (1 - EULER) * stats.norm.ppf(1 - 1 / n)
        + EULER * stats.norm.ppf(1 - 1 / (n * math.e))
    )
    skew = stats.skew(x)
    kurtosis = stats.kurtosis(x, fisher=False)
    z = (sr - sr0) * math.sqrt(periods - 1) / math.sqrt(
        1 - skew * sr + (kurtosis - 1) / 4 * sr**2
    )
    return {"sr": float(sr), "sr0": float(sr0), "dsr": float(stats.norm.cdf(z))}


def walk_forward(table, train, test):
    """Choose on each rolling training block and return the next test rows."""
    if train < 2 or test < 1:
        raise ValueError("At least two training rows and one test row are required.")
    ordered = table.sort_index()
    if len(ordered) < train + test:
        raise ValueError("The table has no complete walk-forward split.")
    rows = []
    for start in range(0, len(ordered) - train - test + 1, test):
        past = ordered.iloc[start:start + train]
        scores = past.mean() / past.std(ddof=1)
        sds = past.std(ddof=1).to_numpy()
        eligible = np.flatnonzero(np.isfinite(scores.to_numpy()) & (sds > 1e-14))
        if not len(eligible):
            raise ValueError("No strategy has a finite training Sharpe ratio.")
        choice = int(eligible[np.argmax(scores.iloc[eligible].to_numpy())])
        future = ordered.iloc[start + train:start + train + test, choice]
        rows.append(pd.DataFrame({"choice": choice, "return": future.to_numpy()}, index=future.index))
    return pd.concat(rows).loc[:, ["choice", "return"]]


variations = pd.read_csv("founder_variations.csv", parse_dates=["date"]).set_index("date")
luck = max_sharpe_by_luck(30, 65, 20000, np.random.default_rng(20261216))
monthly = variations.mean() / variations.std(ddof=1)
best = monthly.idxmax()
result = deflated_sharpe(variations[best], monthly)
out_of_sample = walk_forward(variations, 24, 6)["return"]
walk_sharpe = out_of_sample.mean() / out_of_sample.std(ddof=1) * math.sqrt(12)
print(f"Best of 30 by luck: {luck:.3f}")
print(f"{best}: full-sample Sharpe {monthly[best] * math.sqrt(12):.3f}; DSR {result['dsr']:.3f}")
print(f"Walk-forward Sharpe {walk_sharpe:.3f} over {len(out_of_sample)} months")
