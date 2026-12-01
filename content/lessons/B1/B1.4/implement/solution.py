import numpy as np
import pandas as pd


def covariance_by_hand(X):
    """The (n, n) sample covariance matrix of a (T, n) returns matrix, entry by entry."""
    T, n = X.shape
    if T < 2:
        raise ValueError("a sample covariance needs at least two days")
    centred = X - X.mean(axis=0)
    Sigma = np.zeros((n, n))
    for j in range(n):
        for k in range(n):
            Sigma[j, k] = (centred[:, j] * centred[:, k]).sum() / (T - 1)
    return Sigma


def covariance_matrix(X):
    """The same matrix as one product: (X - mean).T @ (X - mean) / (T - 1)."""
    if X.shape[0] < 2:
        raise ValueError("a sample covariance needs at least two days")
    centred = X - X.mean(axis=0)
    return centred.T @ centred / (X.shape[0] - 1)


def correlation_from_covariance(Sigma):
    """The correlation matrix D^-1 Sigma D^-1, with D the diagonal matrix of volatilities."""
    s = np.sqrt(np.diag(Sigma))
    return Sigma / s[:, None] / s[None, :]


def quadratic_form(w, Sigma):
    """w' Sigma w: the sum over every pair of w[i] * w[j] * Sigma[i, j], by hand."""
    total = 0.0
    for i in range(len(w)):
        for j in range(len(w)):
            total += w[i] * w[j] * Sigma[i, j]
    return total


# Try your functions here. Run executes this file; Submit assesses the functions.
navs = pd.read_csv("fund_prices.csv").pivot(index="date", columns="fund_id", values="nav")
X = navs[["MWEI", "HAEF", "SGBE", "KGLD"]].pct_change(fill_method=None).iloc[1:].to_numpy()
Sigma = covariance_matrix(X)
print(np.abs(covariance_by_hand(X) - Sigma).max())
print(correlation_from_covariance(Sigma).round(3))
print("flagship volatility:", round(float(np.sqrt(quadratic_form(np.array([0.40, 0.15, 0.35, 0.10]), Sigma) * 252)), 4))
