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


# ---- Part 2: the odds ----

def success_rate(success):
    """The share of paths on which the money lasted, and its Monte Carlo standard error."""
    hits = np.asarray(success, dtype=float)
    rate = float(hits.mean())
    return rate, math.sqrt(rate * (1 - rate) / len(hits))


def ending_wealth(path, inflation):
    """Mean, median, 10% and 90% quantiles of the wealth left at the end, in today's money."""
    path = np.asarray(path, dtype=float)
    years = path.shape[1] - 1
    real = path[:, -1] / (1 + inflation) ** years
    return {"mean": float(real.mean()), "median": float(np.median(real)),
            "p10": float(np.quantile(real, 0.10)), "p90": float(np.quantile(real, 0.90))}


def start_and_success(success, returns, first_years):
    """Success after a poor start (first years' growth at or below its 25% quantile) and after any other start."""
    success = np.asarray(success, dtype=bool)
    growth = np.prod(1 + np.asarray(returns, dtype=float)[:, :first_years], axis=1)
    poor = growth <= np.quantile(growth, 0.25)
    return {"poor_start": float(success[poor].mean()), "good_start": float(success[~poor].mean()),
            "poor_share": float(poor.mean())}


returns = draw_returns(MODEL, 30, 100_000, np.random.default_rng(20261201))
path, success = simulate_paths(3_000_000, 100_000, 30, 0.025, returns)
rate, se = success_rate(success)
print(f"The money lasts 30 years on {rate:.2%} of paths (standard error {se:.2%})")
print("Wealth left after 30 years, today's money:", {k: f"GBP {v:,.0f}" for k, v in ending_wealth(path, 0.025).items()})
print("Odds by the first five years:", {k: round(v, 3) for k, v in start_and_success(success, returns, 5).items()})
