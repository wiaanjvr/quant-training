import numpy as np
import pandas as pd


def risk_contributions(weights, cov):
    """Euler split of portfolio volatility: weight, marginal, contribution and share for each holding."""
    S = cov.loc[weights.index, weights.index].to_numpy(dtype=float)
    w = weights.to_numpy(dtype=float)
    g = S @ w
    vol = np.sqrt(w @ g)
    return pd.DataFrame({"weight": w, "marginal": g / vol, "contribution": w * g / vol, "share": w * g / vol ** 2},
                        index=weights.index)


def inverse_volatility_weights(cov):
    """Weights proportional to one over volatility."""
    x = 1 / np.sqrt(np.diag(cov.to_numpy(dtype=float)))
    return pd.Series(x / x.sum(), index=cov.index)


def equal_risk_weights(cov):
    """Equal risk contribution by Newton's method on 1/2 y'Sy - (1/n) sum(log y), then w = y / sum(y)."""
    S = cov.to_numpy(dtype=float)
    n = len(S)
    y = 1 / np.sqrt(np.diag(S))
    for _ in range(100):
        step = np.linalg.solve(S + np.diag(1 / (n * y ** 2)), S @ y - 1 / (n * y))
        t = 1.0
        while np.any(y - t * step <= 0):
            t /= 2
        y = y - t * step
        if np.abs(step).max() < 1e-15:
            break
    return pd.Series(y / y.sum(), index=cov.index)


funds = ["MWEI", "SGBE", "KGLD"]
nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
cov = nav[funds].pct_change().iloc[1:].cov() * 252
print(risk_contributions(pd.Series({"MWEI": 0.6, "SGBE": 0.4, "KGLD": 0.0}), cov).round(4))
erc = equal_risk_weights(cov)
print(erc.round(4).to_dict(), risk_contributions(erc, cov)["share"].round(8).to_dict())
