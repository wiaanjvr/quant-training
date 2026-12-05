import numpy as np
import pandas as pd

from qcheck import check, expect

_nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
FLAG = pd.Series({"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10})
R = _nav[list(FLAG.index)].pct_change().dropna()


def reference(returns, w, rho):
    x = returns.to_numpy()
    sd = x.std(axis=0, ddof=1) * np.sqrt(252)
    v = w.reindex(returns.columns).to_numpy()
    if rho is None:
        centred = x - x.mean(axis=0)
        cov = centred.T @ centred / (len(x) - 1) * 252
    else:
        cov = np.array([[sd[i] * sd[j] * (1.0 if i == j else rho) for j in range(len(sd))] for i in range(len(sd))])
    return float(np.sqrt(v @ cov @ v))


@check("The flagship with its measured correlations", concept="port.portfolio_variance",
       feedback="With rho=None the covariance matrix is the sample covariance of the daily returns, annualised.")
def measured(s):
    expect.close(s.call("stressed_volatility", R, FLAG, None), reference(R, FLAG, None), rel=1e-9, what="stressed_volatility(returns, flagship, None)")


@check("Every correlation at 0.6", concept="port.correlation_instability",
       feedback="Keep the volatilities; put rho in every off-diagonal place of the correlation matrix and 1 on the diagonal.")
def stressed(s):
    expect.close(s.call("stressed_volatility", R, FLAG, 0.6), reference(R, FLAG, 0.6), rel=1e-9, what="stressed_volatility(returns, flagship, 0.6)")


@check("Correlation one gives the weighted sum of volatilities", category="edge", concept="port.portfolio_variance",
       feedback="With every correlation at one there is no diversification: the volatility is the weighted sum.")
def one(s):
    sd = R.std() * np.sqrt(252)
    expect.close(s.call("stressed_volatility", R, FLAG, 1.0), float((FLAG * sd[FLAG.index]).sum()), rel=1e-9,
                 what="stressed_volatility(returns, flagship, 1.0)")
