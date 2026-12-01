"""The advisers' retirement model, as Camille runs it. Do not change it: your code calls it.

A couple has GBP 2,000,000 and spends GBP 75,000 a year in today's money, taken at the start of each year, for 30
years. Each year the portfolio's real price relative R is lognormal: ln R is normal with mean 0.035 and standard
deviation 0.12. A path succeeds if every year's spending can be paid in full.
"""
import numpy as np

WEALTH, SPENDING, YEARS, LOG_MEAN, LOG_SD = 2_000_000, 75_000, 30, 0.035, 0.12


def simulate_success(n, rng):
    """n simulated retirements, drawn only from rng: a boolean array, True where the money lasts all 30 years."""
    relatives = np.exp(rng.normal(LOG_MEAN, LOG_SD, size=(n, YEARS)))
    wealth = np.full(n, float(WEALTH))
    lasted = np.ones(n, dtype=bool)
    for year in range(YEARS):
        wealth = wealth - SPENDING
        lasted &= wealth >= 0
        wealth = np.maximum(wealth, 0.0) * relatives[:, year]
    return lasted
