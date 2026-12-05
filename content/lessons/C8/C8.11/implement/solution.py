import numpy as np
import pandas as pd
from scipy import stats

EULER = 0.5772156649015329


def max_sharpe_by_luck(n_strategies, n_periods, trials, rng, periods_per_year=12):
    """Mean, over trials, of the best annualised Sharpe ratio among n_strategies with no edge at all."""
    best = np.empty(trials)
    for k in range(trials):
        x = rng.standard_normal((n_periods, n_strategies))
        best[k] = (x.mean(axis=0) / x.std(axis=0, ddof=1)).max()
    return float(best.mean() * np.sqrt(periods_per_year))


def deflated_sharpe(best_returns, trial_sharpes):
    """Bailey and Lopez de Prado's deflated Sharpe ratio, all Sharpe ratios per period (not annualised)."""
    x = np.asarray(best_returns, dtype=float)
    srs = np.asarray(trial_sharpes, dtype=float)
    n, t = len(srs), len(x)
    sr = x.mean() / x.std(ddof=1)
    sr0 = np.sqrt(srs.var(ddof=1)) * ((1 - EULER) * stats.norm.ppf(1 - 1 / n) + EULER * stats.norm.ppf(1 - 1 / (n * np.e)))
    skew, kurt = stats.skew(x), stats.kurtosis(x, fisher=False)
    z = (sr - sr0) * np.sqrt(t - 1) / np.sqrt(1 - skew * sr + (kurt - 1) / 4 * sr ** 2)
    return {"sr": float(sr), "sr0": float(sr0), "dsr": float(stats.norm.cdf(z))}


def walk_forward(table, train, test):
    """At each step, the column with the best Sharpe ratio over the training rows, held over the next test rows."""
    rows = []
    start = 0
    while start + train + test <= len(table):
        past = table.iloc[start:start + train]
        sharpe = (past.mean() / past.std(ddof=1)).to_numpy()
        sharpe = np.where(np.isfinite(sharpe), sharpe, -np.inf)
        choice = int(np.argmax(sharpe))
        future = table.iloc[start + train:start + train + test, choice]
        rows.append(pd.DataFrame({"choice": choice, "return": future.to_numpy()}, index=future.index))
        start += test
    return pd.concat(rows)


variations = pd.read_csv("founder_variations.csv", parse_dates=["date"]).set_index("date")
rng = np.random.default_rng(20261216)
print(f"Best of 30 strategies with no edge over 65 months: Sharpe ratio about "
      f"{max_sharpe_by_luck(30, 65, 20000, rng):.3f} on average")
monthly = variations.mean() / variations.std(ddof=1)
best = monthly.idxmax()
result = deflated_sharpe(variations[best], monthly)
print(f"Best over all 65 months: {best}, Sharpe {monthly[best] * np.sqrt(12):.3f}; deflated Sharpe ratio {result['dsr']:.3f}")
oos = walk_forward(variations, 24, 6)["return"]
print(f"Walk-forward (24 months to choose, 6 to hold): Sharpe {oos.mean() / oos.std(ddof=1) * np.sqrt(12):.3f} over {len(oos)} months")
