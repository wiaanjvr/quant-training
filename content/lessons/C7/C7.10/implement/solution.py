import math

import numpy as np
from scipy.stats import norm


def simulate_paths(spot, years, drift, vol, steps, n, rng):
    """Geometric Brownian motion at the real-world drift; the first column is today's price."""
    dt = years / steps
    increments = (drift - vol**2 / 2) * dt + vol * np.sqrt(dt) * rng.standard_normal((n, steps))
    return spot * np.exp(np.hstack([np.zeros((n, 1)), np.cumsum(increments, axis=1)]))


def price_and_delta(kind, spot, strike, years, rate, vol):
    """Black-Scholes price and delta, element by element for arrays of spots."""
    d1 = (np.log(spot / strike) + (rate + vol**2 / 2) * years) / (vol * np.sqrt(years))
    d2 = d1 - vol * np.sqrt(years)
    if kind == "call":
        return spot * norm.cdf(d1) - strike * np.exp(-rate * years) * norm.cdf(d2), norm.cdf(d1)
    return strike * np.exp(-rate * years) * norm.cdf(-d2) - spot * norm.cdf(-d1), norm.cdf(d1) - 1


def delta_hedge_error(times, spots, kind, strike, rate, vol, every=1):
    """Cash left after selling an option, delta hedging it every `every` rows and paying its payoff."""
    single = np.ndim(spots) == 1
    paths = np.atleast_2d(np.asarray(spots, dtype=float))
    times = np.asarray(times, dtype=float)
    expiry, last = times[-1], len(times) - 1
    premium, held = price_and_delta(kind, paths[:, 0], strike, expiry, rate, vol)
    cash = premium - held * paths[:, 0]
    for i in range(1, last + 1):
        cash = cash * math.exp(rate * (times[i] - times[i - 1]))
        if i < last and i % every == 0:
            _, new = price_and_delta(kind, paths[:, i], strike, expiry - times[i], rate, vol)
            cash = cash - (new - held) * paths[:, i]
            held = new
    payoff = np.maximum(paths[:, -1] - strike, 0.0) if kind == "call" else np.maximum(strike - paths[:, -1], 0.0)
    error = cash + held * paths[:, -1] - payoff
    return float(error[0]) if single else error


def hedge_face(position_dv01, hedge_dv01_per_100):
    """Face of the hedge bond to sell so that its DV01 cancels the position's."""
    return 100 * position_dv01 / hedge_dv01_per_100


def breakeven_fall(spot, strike, premium):
    """The fall beyond which a protective put has paid back its premium."""
    return 1 - (strike - premium) / spot


def annual_cost(premium, spot, years):
    """The premium as a fraction of the spot, per year."""
    return premium / spot / years


paths = simulate_paths(1139.57, 364 / 365, 0.06, 0.2659, 252, 2000, np.random.default_rng(20261201))
errors = delta_hedge_error(np.linspace(0, 364 / 365, 253), paths, "call", 1140.0, 0.033952, 0.2659)
print(f"daily hedge of a sold at-the-money call: error mean {errors.mean():.2f}, standard deviation {errors.std(ddof=1):.2f}")
print(f"hedge face {hedge_face(5129, 0.1707):,.0f}; breakeven fall {breakeven_fall(1139.57, 1026, 68.37):.4f}; "
      f"annual cost {annual_cost(68.37, 1139.57, 364 / 365):.4f}")
