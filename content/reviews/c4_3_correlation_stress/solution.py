import numpy as np
import pandas as pd


def stressed_volatility(returns, weights, rho=None):
    """Annualised portfolio volatility with each fund's own volatility and every pairwise correlation set to rho."""
    vols = returns.std() * np.sqrt(252)
    corr = returns.corr().to_numpy()
    if rho is not None:
        corr = np.full(corr.shape, float(rho))
        np.fill_diagonal(corr, 1.0)
    cov = np.outer(vols, vols) * corr
    w = weights.reindex(returns.columns).fillna(0.0).to_numpy()
    return float(np.sqrt(w @ cov @ w))


nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
flagship = pd.Series({"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10})
returns = nav[flagship.index].pct_change().dropna()
print(round(stressed_volatility(returns, flagship), 4), round(stressed_volatility(returns, flagship, 0.6), 4))
