import math

import numpy as np
from scipy.stats import norm


def simulate_paths(spot, years, rate, vol, steps, n, rng, income=0.0):
    """Risk-neutral geometric Brownian motion at `steps` equal steps; the first column is today's price."""
    dt = years / steps
    increments = (rate - income - vol**2 / 2) * dt + vol * math.sqrt(dt) * rng.standard_normal((n, steps))
    logs = np.hstack([np.zeros((n, 1)), np.cumsum(increments, axis=1)])
    return spot * np.exp(logs)


def price_payoff(payoff, paths, rate, years):
    """The mean discounted payoff over the paths and its standard error."""
    paid = math.exp(-rate * years) * np.asarray(payoff(paths), dtype=float)
    return float(paid.mean()), float(paid.std(ddof=1) / math.sqrt(len(paid)))


def black_scholes_put(spot, strike, years, rate, vol):
    d1 = (math.log(spot / strike) + (rate + vol**2 / 2) * years) / (vol * math.sqrt(years))
    d2 = d1 - vol * math.sqrt(years)
    return strike * math.exp(-rate * years) * norm.cdf(-d2) - spot * norm.cdf(-d1)


SPOT, STRIKE, YEARS, RATE, VOL = 38.07, 32.0, 731 / 365, 0.025135, 0.4860
paths = simulate_paths(SPOT, YEARS, RATE, VOL, 24, 250_000, np.random.default_rng(20261201))
asian, asian_se = price_payoff(lambda p: np.maximum(STRIKE - p[:, 1:].mean(axis=1), 0.0), paths, RATE, YEARS)
plain = black_scholes_put(SPOT, STRIKE, YEARS, RATE, VOL)
d2 = (math.log(SPOT / STRIKE) + (RATE - VOL**2 / 2) * YEARS) / (VOL * math.sqrt(YEARS))

FINDINGS = {
    "plain_put": plain,
    "asian_put": asian,
    "asian_standard_error": asian_se,
    "asian_discount": 1 - asian / plain,
    "prob_below_floor": float(norm.cdf(-d2)),
    "risk_neutral_is_forecast": False,
    "explanation": "The average of 24 closes moves far less than the final close, so the put pays less often and less; it is "
                   "cheaper because it protects less, above all against a fall late in the two years.",
}
print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in FINDINGS.items()})
