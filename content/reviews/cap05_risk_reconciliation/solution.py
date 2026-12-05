import math

import numpy as np
import pandas as pd


def euler_components(exposures, covariance):
    """Signed Euler volatility contributions for labelled sleeves and factors."""
    values = pd.DataFrame(exposures, copy=True, dtype=float)
    cov = pd.DataFrame(covariance, copy=True, dtype=float)
    if set(values.columns) != set(cov.index) or list(cov.index) != list(cov.columns):
        raise ValueError("exposures and covariance must have the same labelled factors")
    values = values.reindex(columns=cov.columns)
    total = values.sum()
    variance = float(total @ cov @ total)
    if variance <= 0:
        raise ValueError("portfolio variance must be positive")
    volatility = math.sqrt(variance)
    component = values.to_numpy() @ (cov.to_numpy() @ total.to_numpy()) / volatility
    return pd.DataFrame({"component": component, "share": component / volatility}, index=values.index)
