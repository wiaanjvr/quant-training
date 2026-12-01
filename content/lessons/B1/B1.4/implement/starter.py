import numpy as np
import pandas as pd


def covariance_by_hand(X):
    """The (n, n) sample covariance matrix of a (T, n) returns matrix, entry by entry."""
    ...


def covariance_matrix(X):
    """The same matrix as one product: (X - mean).T @ (X - mean) / (T - 1)."""
    ...


def correlation_from_covariance(Sigma):
    """The correlation matrix D^-1 Sigma D^-1, with D the diagonal matrix of volatilities."""
    ...


def quadratic_form(w, Sigma):
    """w' Sigma w: the sum over every pair of w[i] * w[j] * Sigma[i, j], by hand."""
    ...


# Try your functions here. Run executes this file; Submit assesses the functions.
navs = pd.read_csv("fund_prices.csv").pivot(index="date", columns="fund_id", values="nav")
X = navs[["MWEI", "HAEF", "SGBE", "KGLD"]].pct_change(fill_method=None).iloc[1:].to_numpy()
print(covariance_by_hand(X))
print(np.cov(X, rowvar=False))
