# Assessment: forty regressions, one factorisation.
import numpy as np
import pandas as pd
import scipy.linalg


def _fit(F, Y):
    """QR of the design matrix [1, F], and the coefficients for every column of Y."""
    F = np.asarray(F, dtype=float)
    Y = np.asarray(Y, dtype=float)
    X = np.column_stack([np.ones(F.shape[0]), F])
    Q, R = np.linalg.qr(X)
    coefficients = scipy.linalg.solve_triangular(R, Q.T @ Y)
    return Q, coefficients, Y


def factor_betas(F, Y):
    """The slopes of each asset on the drivers, with an intercept: shape (k, m)."""
    _, coefficients, _ = _fit(F, Y)
    return coefficients[1:]


def residuals(F, Y):
    """Each asset's returns less the projection onto [1, F]: shape (T, m)."""
    Q, _, Y = _fit(F, Y)
    return Y - Q @ (Q.T @ Y)


def r_squared(F, Y):
    """One minus the residual sum of squares over the total sum of squares about the mean, per asset."""
    Y = np.asarray(Y, dtype=float)
    unexplained = (residuals(F, Y) ** 2).sum(axis=0)
    total = ((Y - Y.mean(axis=0)) ** 2).sum(axis=0)
    return 1.0 - unexplained / total


tickers = list(pd.read_csv("equity_sleeve.csv")["ticker"])
closes = pd.read_csv("prices.csv").pivot(index="date", columns="ticker", values="close")[tickers]
Y = closes.pct_change(fill_method=None).iloc[1:].to_numpy()
navs = pd.read_csv("fund_prices.csv").pivot(index="date", columns="fund_id", values="nav")
F = navs[["MWEI", "SGBE", "KGLD", "CPIT"]].pct_change(fill_method=None).iloc[1:].to_numpy()

betas = factor_betas(F, Y)
fit = pd.Series(r_squared(F, Y), index=tickers).sort_values()
print("median R squared:", round(float(fit.median()), 3), "| lowest:", fit.round(3).head(3).to_dict(), "| highest:", fit.round(3).tail(3).to_dict())
print("beta to MWEI, from", round(float(betas[0].min()), 2), "to", round(float(betas[0].max()), 2))
