import numpy as np
import pandas as pd


def forecast_income(revenue_m, growth, drivers, base_year):
    """Driver-based income statement for the years after `base_year`, computed with arrays."""
    ...


drivers = {"gross_margin": 0.42, "opex_ratio": 0.29, "da_ratio": 0.025, "interest_m": 6.0, "tax_rate": 0.25}
print(forecast_income(1203.22, [0.06, 0.05, 0.04], drivers, 2025))
