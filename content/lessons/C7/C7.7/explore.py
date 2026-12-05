# Explore: Isobel's 32 put and 48 call on 10 August 2026, three ways. Nothing here is graded.
import math

import numpy as np
from scipy.stats import norm

spot, rate, years = 38.07, 0.025135, 731 / 365      # Halcyon, EUR 2Y zero (continuous), 10 Aug 2026 to 10 Aug 2028
vol = 0.4860                                         # historical: 252 daily log returns, sqrt(252)
steps = 100                                          # binomial tree steps
paths = 100_000                                      # Monte Carlo paths
rng = np.random.default_rng(20261201)


def black_scholes(kind, S, K, T, r, sigma):
    d1 = (math.log(S / K) + (r + sigma**2 / 2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    if kind == "call":
        return S * norm.cdf(d1) - K * math.exp(-r * T) * norm.cdf(d2)
    return K * math.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)


def tree(kind, S, K, T, r, sigma, n):
    """Cox-Ross-Rubinstein: work back from the payoffs, discounting each step."""
    dt = T / n
    u = math.exp(sigma * math.sqrt(dt))
    d = 1 / u
    p = (math.exp(r * dt) - d) / (u - d)
    prices = S * u ** np.arange(n, -1, -1) * d ** np.arange(0, n + 1)
    values = np.maximum(prices - K, 0) if kind == "call" else np.maximum(K - prices, 0)
    for _ in range(n):
        values = math.exp(-r * dt) * (p * values[:-1] + (1 - p) * values[1:])
    return values[0]


def simulate(kind, S, K, T, r, sigma, n, rng):
    """Risk-neutral terminal prices; the discounted mean payoff and its standard error."""
    terminal = S * np.exp((r - sigma**2 / 2) * T + sigma * math.sqrt(T) * rng.standard_normal(n))
    paid = math.exp(-r * T) * (np.maximum(terminal - K, 0) if kind == "call" else np.maximum(K - terminal, 0))
    return paid.mean(), paid.std(ddof=1) / math.sqrt(n)


for kind, strike in (("put", 32.0), ("call", 48.0)):
    formula = black_scholes(kind, spot, strike, years, rate, vol)
    mc, se = simulate(kind, spot, strike, years, rate, vol, paths, rng)
    print(f"{strike:.0f} {kind:4}  formula {formula:.4f}  tree({steps}) {tree(kind, spot, strike, years, rate, vol, steps):.4f}"
          f"  Monte Carlo {mc:.4f} (standard error {se:.4f})")
