import numpy as np
import pandas as pd


def shrink_means(mu, se, prior, prior_sd):
    """B4.11's normal-normal posterior mean of each share's expected return, pulled towards its prior."""
    se = se.reindex(mu.index)
    B = se ** 2 / (se ** 2 + prior_sd ** 2)
    return B * prior.reindex(mu.index) + (1 - B) * mu


def shrink_covariance(cov, intensity):
    """(1 - intensity) cov + intensity F, with F the constant-correlation target (variances kept)."""
    S = cov.to_numpy(dtype=float)
    n = len(S)
    sd = np.sqrt(np.diag(S))
    rbar = ((S / np.outer(sd, sd)).sum() - n) / (n * (n - 1))
    F = rbar * np.outer(sd, sd)
    np.fill_diagonal(F, np.diag(S))
    return pd.DataFrame((1 - intensity) * S + intensity * F, index=cov.index, columns=cov.columns)


def bootstrap_weights(returns, optimiser, n_resamples, rng):
    """The optimiser's weights on n_resamples resamples of whole days, drawn with replacement from rng."""
    n = len(returns)
    rows = []
    for _ in range(n_resamples):
        drawn = returns.iloc[rng.integers(0, n, n)]
        rows.append(pd.Series(optimiser(drawn.mean() * 252, drawn.cov() * 252)))
    return pd.DataFrame(rows).reindex(columns=returns.columns).reset_index(drop=True)


def turnover(old, new):
    """Sum of absolute weight changes; a ticker missing from one side counts as zero there."""
    return float(new.sub(old, fill_value=0).abs().sum())


securities = pd.read_csv("securities.csv")
tickers = sorted(securities.loc[securities["currency"] == "USD", "ticker"])
prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
window = prices[tickers].pct_change().iloc[1:].loc[:"2026-09-30"].iloc[-252:]
prior = pd.read_csv("equilibrium_quarterly.csv", parse_dates=["date"])
prior = prior[prior["date"] == "2026-09-30"].set_index("ticker")["expected_return"]

mu = window.mean() * 252
se = window.std() * np.sqrt(252) / np.sqrt(len(window) / 252)
B = se ** 2 / (se ** 2 + 0.02 ** 2)
print(f"weight on the history: {(1 - B).min():.4f} to {(1 - B).max():.4f}")
print("posterior means:", shrink_means(mu, se, prior, 0.02).round(4).to_dict())
