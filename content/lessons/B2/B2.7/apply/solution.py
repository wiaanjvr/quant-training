# Why the trend fit fails: fit_hessian, stable_rate, condition_number, fit_growth, then RAW_CONDITION,
# CENTRED_CONDITION and GROWTH, to Tobias's specification.
import numpy as np
import pandas as pd

from growth_fit import fit_trend

TICKERS = ["BWS", "TMH", "ALD", "HLD", "SBT", "ABE"]


def fit_hessian(x):
    """Hessian of the mean squared error of a + b x in (a, b): 2 [[1, mean x], [mean x, mean x^2]], whatever y is."""
    x = np.asarray(x, dtype=float)
    return 2 * np.array([[1.0, x.mean()], [x.mean(), (x**2).mean()]])


def stable_rate(x):
    """Gradient descent diverges above 2 / (largest eigenvalue): the steepest direction sets the limit."""
    return float(2 / np.linalg.eigvalsh(fit_hessian(x))[-1])


def condition_number(x):
    """Largest over smallest eigenvalue: roughly how many steps plain descent needs, per factor of e of accuracy."""
    eigenvalues = np.linalg.eigvalsh(fit_hessian(x))
    return float(eigenvalues[-1] / eigenvalues[0])


def fit_growth(years, revenue, tol=1e-10):
    """(growth, steps): the least-squares trend of log revenue, by gradient descent on standardised years.

    Standardising makes the Hessian 2I, so a rate of 0.25 halves the error every step on any data."""
    years = np.asarray(years, dtype=float)
    y = np.log(np.asarray(revenue, dtype=float))
    centre, spread = years.mean(), years.std()
    z = (years - centre) / spread
    params = np.zeros(2)
    for steps in range(1001):
        residuals = params[0] + params[1] * z - y
        gradient = np.array([2 * residuals.mean(), 2 * (residuals * z).mean()])
        if np.linalg.norm(gradient) <= tol:
            return float(np.exp(params[1] / spread) - 1), steps
        params = params - 0.25 * gradient
    raise RuntimeError("the trend fit did not converge in 1,000 steps")


fundamentals = pd.read_csv("fundamentals.csv")
raw_years = np.arange(2021, 2026, dtype=float)
RAW_CONDITION = condition_number(raw_years)
CENTRED_CONDITION = condition_number(raw_years - raw_years.mean())

GROWTH = {}
for ticker in TICKERS:
    rows = fundamentals[fundamentals["ticker"] == ticker].sort_values("fiscal_year")
    GROWTH[ticker] = fit_growth(rows["fiscal_year"], rows["revenue_m"])[0]

print(f"Raw years: condition {RAW_CONDITION:.3g}, stable rate {stable_rate(raw_years):.3g}; centred: {CENTRED_CONDITION:g}")
for ticker, growth in GROWTH.items():
    print(f"{ticker}: {growth:+.2%} a year")
