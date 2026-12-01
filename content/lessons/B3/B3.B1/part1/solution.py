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


def test_constant_return_matches_hand_arithmetic():
    """Two years at 10% with 2% inflation: (1000 - 100) x 1.1 = 990, then (990 - 102) x 1.1 = 976.8."""
    path, ok = simulate_paths(1000.0, 100.0, 2, 0.02, np.full((1, 2), 0.10))
    assert np.allclose(path[0], [1000.0, 990.0, 976.8])
    assert ok[0]


def test_spending_rises_with_inflation():
    """At a zero return, three years of 100 rising at 50% use exactly 100 + 150 + 225 = 475, and that is a success."""
    path, ok = simulate_paths(475.0, 100.0, 3, 0.5, np.zeros((1, 3)))
    assert np.allclose(path[0], [475.0, 375.0, 225.0, 0.0]) and ok[0]
    path, ok = simulate_paths(474.0, 100.0, 3, 0.5, np.zeros((1, 3)))
    assert not ok[0]


def test_failure_is_permanent():
    """Short in year 2: the path fails and stays at 0, even after a year of +200%."""
    path, ok = simulate_paths(150.0, 100.0, 3, 0.0, np.array([[0.0, 0.0, 2.0]]))
    assert not ok[0]
    assert path[0, 2] == 0.0 and path[0, 3] == 0.0


def test_withdrawal_comes_before_growth():
    """One year at +50%: (100 - 50) x 1.5 = 75, not 100 x 1.5 - 50 = 100."""
    path, _ = simulate_paths(100.0, 50.0, 1, 0.0, np.array([[0.5]]))
    assert np.isclose(path[0, 1], 75.0)


mean, sd = portfolio_moments(MODEL)
print(f"A year's portfolio return: mean {mean:.4f}, standard deviation {sd:.4f}")
returns = draw_returns(MODEL, 30, 100_000, np.random.default_rng(20261201))
path, lasted = simulate_paths(3_000_000, 100_000, 30, 0.025, returns)
print(f"Simulated returns: mean {returns.mean():.4f}, standard deviation {returns.std(ddof=1):.4f}; "
      f"the money lasts on {lasted.mean():.1%} of paths")
