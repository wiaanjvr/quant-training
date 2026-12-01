import itertools

import numpy as np
import pandas as pd


def portfolio_variance(weights, returns):
    """Var(sum of w_i R_i) as the double sum of w_i w_j Cov(R_i, R_j), sample covariances with ddof=1."""
    total = 0.0
    for i, w_i in weights.items():
        for j, w_j in weights.items():
            total += w_i * w_j * returns[i].cov(returns[j])
    return float(total)


def equal_weight_vol(returns, n):
    """Annualised volatility of an equally weighted portfolio of n names: v/n + (1 - 1/n) c."""
    names = list(returns.columns)
    average_var = np.mean([returns[i].var() for i in names])
    average_cov = np.mean([returns[i].cov(returns[j]) for i, j in itertools.combinations(names, 2)])
    return float(np.sqrt(252 * (average_var / n + (1 - 1 / n) * average_cov)))


def candidate_effect(weights, returns, candidate):
    """What a candidate would do to the book: covariance, the small-slice test, the best share, its bad-day mean."""
    book = sum(w * returns[t] for t, w in weights.items())
    y = returns[candidate]
    var_p, var_y, cov = book.var(), y.var(), book.cov(y)
    bad = book <= np.quantile(book, 0.05)
    return {
        "covariance": float(cov),
        "lowers_risk": bool(cov < var_p),
        "best_share": float((var_p - cov) / (var_p + var_y - 2 * cov)),
        "bad_day_mean": float(y[bad].mean()),
    }


closes = pd.read_csv("prices.csv").pivot(index="date", columns="ticker", values="close").sort_index()
returns = closes.pct_change().iloc[1:]
book = pd.read_csv("okafor_usd_book.csv")
weights = dict(zip(book["ticker"], book["market_value_usd"] / book["market_value_usd"].sum()))

print(f"Okafor USD book: volatility {np.sqrt(252 * portfolio_variance(weights, returns)):.2%}")
print("Equal weight:", {n: f"{equal_weight_vol(returns, n):.1%}" for n in (1, 10, 60)})
for ticker in ("ABE", "EMW", "BMH", "ELB"):
    effect = candidate_effect(weights, returns, ticker)
    print(f"{ticker}: lowers risk {effect['lowers_risk']}, best share {effect['best_share']:.3f}, "
          f"mean on the book's worst days {effect['bad_day_mean']:+.2%}")
