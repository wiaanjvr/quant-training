import math

import numpy as np
from scipy.stats import norm


def bump_greeks(price, spot, years, rate, vol):
    """Central differences with steps scaled to each input: relative for spot and time, absolute for vol and rate."""
    def central(f, x, step):
        return (f(x + step) - f(x - step)) / (2 * step)

    ds, dg, dt = 1e-4 * spot, 1e-3 * spot, 1e-4 * years
    base = price(spot, years, rate, vol)
    return {
        "delta": central(lambda s: price(s, years, rate, vol), spot, ds),
        "gamma": (price(spot + dg, years, rate, vol) - 2 * base + price(spot - dg, years, rate, vol)) / dg**2,
        "vega": central(lambda v: price(spot, years, rate, v), vol, 1e-4),
        "theta": -central(lambda t: price(spot, t, rate, vol), years, dt),
        "rho": central(lambda r: price(spot, years, r, vol), rate, 1e-4),
    }


def simulated_delta(payoff, spot, years, rate, vol, n, rng):
    """Delta of a simulated price by a central difference with common random numbers, and its standard error."""
    h = 1e-3 * spot
    growth = np.exp((rate - vol**2 / 2) * years + vol * math.sqrt(years) * rng.standard_normal(n))
    per_path = math.exp(-rate * years) * (payoff((spot + h) * growth) - payoff((spot - h) * growth)) / (2 * h)
    return float(per_path.mean()), float(per_path.std(ddof=1) / math.sqrt(n))


def black_scholes(kind, spot, strike, years, rate, vol):
    d1 = (math.log(spot / strike) + (rate + vol**2 / 2) * years) / (vol * math.sqrt(years))
    d2 = d1 - vol * math.sqrt(years)
    if kind == "call":
        return spot * norm.cdf(d1) - strike * math.exp(-rate * years) * norm.cdf(d2)
    return strike * math.exp(-rate * years) * norm.cdf(-d2) - spot * norm.cdf(-d1)


def position(spot, years, rate, vol):
    """Isobel's position per share: the share, the long 32 put and the short 50 call."""
    return spot + black_scholes("put", spot, 32.0, years, rate, vol) - black_scholes("call", spot, 50.0, years, rate, vol)


SPOT, YEARS, RATE, VOL = 46.14, 650 / 365, 0.025388, 0.4549
g = bump_greeks(position, SPOT, YEARS, RATE, VOL)
move = -0.3 * SPOT
full = position(SPOT + move, YEARS, RATE, VOL) - position(SPOT, YEARS, RATE, VOL)
estimate = g["delta"] * move + 0.5 * g["gamma"] * move**2
call_delta, call_se = simulated_delta(lambda s: np.maximum(s - 50.0, 0.0), SPOT, YEARS, RATE, VOL, 200_000,
                                      np.random.default_rng(20261201))

FINDINGS = {
    "position_delta": g["delta"],
    "position_gamma": g["gamma"],
    "position_vega": g["vega"],
    "position_theta": g["theta"],
    "crash_full": full,
    "crash_delta_gamma": estimate,
    "crash_error": estimate - full,
    "call_delta_simulated": call_delta,
    "call_delta_standard_error": call_se,
    "explanation": "Greeks describe small moves; a 30% fall is not small, so stress tests revalue fully, and a simulated Greek "
                   "is only usable when both bumped prices share their random draws.",
}
print({k: (round(v, 5) if isinstance(v, float) else v) for k, v in FINDINGS.items()})
