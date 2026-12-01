import numpy as np
import pandas as pd
import scipy.linalg


def fit_curve(years, yields):
    """Least-squares coefficients [a, b, c] of a + b T + c T^2, by QR, and the residuals."""
    T = np.asarray(years, dtype=float)
    y = np.asarray(yields, dtype=float)
    X = np.column_stack([np.ones(len(T)), T, T**2])
    Q, R = np.linalg.qr(X)
    coefficients = scipy.linalg.solve_triangular(R, Q.T @ y)
    return coefficients, y - X @ coefficients


years_of = {"3M": 0.25, "6M": 0.5, "1Y": 1, "2Y": 2, "5Y": 5, "10Y": 10, "30Y": 30}
curves = pd.read_csv("yield_curves.csv")
gilts = curves[(curves["date"] == "2026-10-30") & (curves["currency"] == "GBP")]
coefficients, residuals = fit_curve(gilts["tenor"].map(years_of).to_numpy(), gilts["yield"].to_numpy())
print("a, b, c:", coefficients)
print("misses in basis points:", (residuals / 0.0001).round(1))
