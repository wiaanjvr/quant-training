"""Tobias's trend routine, as it runs today. Do not edit: call it to see the symptoms."""
import numpy as np


def fit_trend(years, revenue, learning_rate=0.01, steps=5000):
    """Fit log(revenue) = a + b * year by gradient descent and return the annual growth rate, exp(b) - 1."""
    years = np.asarray(years, dtype=float)
    y = np.log(np.asarray(revenue, dtype=float))
    a = b = 0.0
    for _ in range(steps):
        residuals = a + b * years - y
        a -= learning_rate * 2 * residuals.mean()
        b -= learning_rate * 2 * (residuals * years).mean()
    return float(np.exp(b) - 1)
