import math

import numpy as np
from scipy.stats import norm


def check_kind(kind):
    if kind not in ("call", "put"):
        raise ValueError(f"unknown option kind {kind!r}: use 'call' or 'put'")


def payoff(kind, prices, strike):
    return np.maximum(prices - strike, 0.0) if kind == "call" else np.maximum(strike - prices, 0.0)


def black_scholes(kind, spot, strike, years, rate, vol, income=0.0):
    """Black-Scholes-Merton price of a European call or put."""
    check_kind(kind)
    d1 = (math.log(spot / strike) + (rate - income + vol**2 / 2) * years) / (vol * math.sqrt(years))
    d2 = d1 - vol * math.sqrt(years)
    if kind == "call":
        return spot * math.exp(-income * years) * norm.cdf(d1) - strike * math.exp(-rate * years) * norm.cdf(d2)
    return strike * math.exp(-rate * years) * norm.cdf(-d2) - spot * math.exp(-income * years) * norm.cdf(-d1)


def binomial_price(kind, spot, strike, years, rate, vol, steps, income=0.0):
    """Cox-Ross-Rubinstein tree: payoffs at expiry, then risk-neutral averages discounted back one step at a time."""
    check_kind(kind)
    dt = years / steps
    u = math.exp(vol * math.sqrt(dt))
    d = 1 / u
    p = (math.exp((rate - income) * dt) - d) / (u - d)
    j = np.arange(steps + 1)
    values = payoff(kind, spot * u ** (steps - j) * d ** j, strike)
    for _ in range(steps):
        values = math.exp(-rate * dt) * (p * values[:-1] + (1 - p) * values[1:])
    return float(values[0])


def monte_carlo_price(kind, spot, strike, years, rate, vol, n, rng, income=0.0):
    """Mean discounted payoff over n risk-neutral draws of S_T, with its standard error."""
    check_kind(kind)
    z = rng.standard_normal(n)
    terminal = spot * np.exp((rate - income - vol**2 / 2) * years + vol * math.sqrt(years) * z)
    paid = math.exp(-rate * years) * payoff(kind, terminal, strike)
    return float(paid.mean()), float(paid.std(ddof=1) / math.sqrt(n))


SPOT, YEARS, RATE, VOL = 38.07, 731 / 365, 0.025135, 0.4860
rng = np.random.default_rng(20261201)
for kind, strike in (("put", 32.0), ("call", 48.0)):
    price, se = monte_carlo_price(kind, SPOT, strike, YEARS, RATE, VOL, 100_000, rng)
    print(f"{kind} {strike}: formula {black_scholes(kind, SPOT, strike, YEARS, RATE, VOL):.4f}, "
          f"tree {binomial_price(kind, SPOT, strike, YEARS, RATE, VOL, 500):.4f}, simulation {price:.4f} (se {se:.4f})")
