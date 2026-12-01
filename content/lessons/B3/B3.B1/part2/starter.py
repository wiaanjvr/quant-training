# Part 2: the odds. The reference code for Part 1 is below; write success_rate, ending_wealth and
# start_and_success under it, to the brief.
import math

import numpy as np

MODEL = {"w_equity": 0.6, "mu_e": 0.07, "sd_e": 0.17, "mu_b": 0.035, "sd_b": 0.06, "rho": 0.2, "df": None}


def portfolio_moments(model):
    """Mean and standard deviation of a year's portfolio return: Var(aX + bY) = a^2 Var X + b^2 Var Y + 2ab Cov."""
    w = model["w_equity"]
    mean = w * model["mu_e"] + (1 - w) * model["mu_b"]
    cov = model["rho"] * model["sd_e"] * model["sd_b"]
    var = w**2 * model["sd_e"] ** 2 + (1 - w) ** 2 * model["sd_b"] ** 2 + 2 * w * (1 - w) * cov
    return mean, math.sqrt(var)


def unit_shocks(shape, df, rng):
    """Independent shocks with mean 0 and variance 1: standard normal, or Student t scaled to variance 1."""
    if df is None:
        return rng.standard_normal(shape)
    return rng.standard_t(df, shape) * math.sqrt((df - 2) / df)


def draw_returns(model, years, paths, rng):
    """A (paths, years) array of the portfolio's annual returns, drawn only from rng."""
    z1 = unit_shocks((paths, years), model["df"], rng)
    z2 = unit_shocks((paths, years), model["df"], rng)
    rho = model["rho"]
    equity = model["mu_e"] + model["sd_e"] * z1
    bonds = model["mu_b"] + model["sd_b"] * (rho * z1 + math.sqrt(1 - rho**2) * z2)
    return model["w_equity"] * equity + (1 - model["w_equity"]) * bonds


def simulate_paths(wealth, spending, years, inflation, returns):
    """Wealth paths, shape (paths, years + 1), and whether every year's spending was met.

    Each year: withdraw that year's inflation-indexed spending at the start; a path that cannot pay it in full has
    failed and holds 0 from then on; the rest grows by the year's return, floored at -100%.
    """
    returns = np.asarray(returns, dtype=float)
    paths = returns.shape[0]
    path = np.empty((paths, years + 1))
    path[:, 0] = wealth
    current = np.full(paths, float(wealth))
    lasted = np.ones(paths, dtype=bool)
    for year in range(years):
        current = current - spending * (1 + inflation) ** year
        lasted &= current >= 0
        current = np.where(lasted, current, 0.0)
        current = np.maximum(current * (1 + returns[:, year]), 0.0)
        path[:, year + 1] = current
    return path, lasted

