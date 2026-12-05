import numpy as np
import pandas as pd


def shrink_to_constant_correlation(cov, intensity):
    """(1 - intensity) cov + intensity F, F with cov's variances and the average correlation everywhere else."""
    S = cov.to_numpy(dtype=float)
    n = len(S)
    sd = np.sqrt(np.diag(S))
    rbar = ((S / np.outer(sd, sd)).sum() - n) / (n * (n - 1))
    F = rbar * np.outer(sd, sd)
    np.fill_diagonal(F, np.diag(S))
    return pd.DataFrame((1 - intensity) * S + intensity * F, index=cov.index, columns=cov.columns)


securities = pd.read_csv("securities.csv")
gbp = sorted(securities.loc[securities["currency"] == "GBP", "ticker"])
prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
cov = prices[gbp].pct_change().iloc[-126:].cov() * 252
w = np.full(len(gbp), 1 / len(gbp))
print(f"raw: {np.sqrt(w @ cov.to_numpy() @ w):.4f}")
print(f"shrunk: {np.sqrt(w @ shrink_to_constant_correlation(cov, 0.5).to_numpy() @ w):.4f}")
