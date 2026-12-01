import numpy as np
import pandas as pd


def sample_covariance(x, y):
    """Sample covariance with ddof=1: the products of deviations from each mean, over n - 1."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    return float(((x - x.mean()) * (y - y.mean())).sum() / (len(x) - 1))


def mix_volatility(p, y, shares):
    """Annualised volatility of (1 - w) p + w y for each share w, from Var(aX + bY)."""
    vp, vy, cov = sample_covariance(p, p), sample_covariance(y, y), sample_covariance(p, y)
    return [float(np.sqrt(252 * ((1 - w) ** 2 * vp + w**2 * vy + 2 * w * (1 - w) * cov))) for w in shares]


def best_share(p, y):
    """The share of y that minimises the variance of the mix."""
    vp, vy, cov = sample_covariance(p, p), sample_covariance(y, y), sample_covariance(p, y)
    return (vp - cov) / (vp + vy - 2 * cov)


def bad_day_mean(y, p, q):
    """E[Y | P at or below its q quantile]: the mean of y on p's worst days."""
    p, y = np.asarray(p, dtype=float), np.asarray(y, dtype=float)
    return float(y[p <= np.quantile(p, q)].mean())


prices = pd.read_csv("fund_prices.csv")
returns = prices.pivot(index="date", columns="fund_id", values="nav").sort_index().pct_change().iloc[1:]
balanced = 0.6 * returns["MWEI"] + 0.4 * returns["SGBE"]
gold = returns["KGLD"]
print("Volatility at 0, 10% and 30% gold:", [f"{v:.2%}" for v in mix_volatility(balanced, gold, [0, 0.1, 0.3])])
w = best_share(balanced, gold)
print(f"Best share of gold {w:.3f}, volatility {mix_volatility(balanced, gold, [w])[0]:.2%}")
print(f"Gold on the portfolio's worst 5% of days {bad_day_mean(gold, balanced, 0.05):+.3%}; on all days {gold.mean():+.3%}")
