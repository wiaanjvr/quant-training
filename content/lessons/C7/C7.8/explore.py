# Explore: Isobel's collar, its Greeks by formula and by bumping, and the Taylor expansion of her gain. Not graded.
import math

import numpy as np
from scipy.stats import norm

SHARES, PUT_K, CALL_K = 1_500_000, 32.0, 50.0
marks = {"10 Aug": dict(spot=38.07, years=731 / 365, rate=0.025135, vol=0.4860),
         "30 Oct": dict(spot=46.14, years=650 / 365, rate=0.025388, vol=0.4549)}
h = 1e-4                         # relative bump of the spot for finite differences
bump_seed_up, bump_seed_down = 1, 1


def bs(kind, spot, strike, years, rate, vol):
    d1 = (math.log(spot / strike) + (rate + vol**2 / 2) * years) / (vol * math.sqrt(years))
    d2 = d1 - vol * math.sqrt(years)
    if kind == "call":
        return spot * norm.cdf(d1) - strike * math.exp(-rate * years) * norm.cdf(d2)
    return strike * math.exp(-rate * years) * norm.cdf(-d2) - spot * norm.cdf(-d1)


def position_value(spot, years, rate, vol):
    """One share, a long 32 put and a short 50 call."""
    return spot + bs("put", spot, PUT_K, years, rate, vol) - bs("call", spot, CALL_K, years, rate, vol)


def formula_delta_gamma(spot, years, rate, vol):
    out = []
    for strike, sign in ((PUT_K, 1), (CALL_K, -1)):
        d1 = (math.log(spot / strike) + (rate + vol**2 / 2) * years) / (vol * math.sqrt(years))
        delta = norm.cdf(d1) - (1 if strike == PUT_K else 0)
        out.append((sign * delta, sign * norm.pdf(d1) / (spot * vol * math.sqrt(years))))
    return 1 + out[0][0] + out[1][0], out[0][1] + out[1][1]


for day, m in marks.items():
    delta, gamma = formula_delta_gamma(**m)
    up, mid, down = (position_value(m["spot"] * (1 + x * h), m["years"], m["rate"], m["vol"]) for x in (1, 0, -1))
    bumped_delta = (up - down) / (2 * h * m["spot"])
    bumped_gamma = (up - 2 * mid + down) / (h * m["spot"]) ** 2
    print(f"{day}: delta {delta:.6f} (bumped {bumped_delta:.6f}), gamma {gamma:.6f} (bumped {bumped_gamma:.6f})")

a, b = marks["10 Aug"], marks["30 Oct"]
delta, gamma = formula_delta_gamma(**a)
actual = position_value(**b) - position_value(**a)
dS = b["spot"] - a["spot"]
print(f"\nshares gained EUR {SHARES * dS:,.0f}; the position EUR {SHARES * actual:,.0f}")
print(f"delta term EUR {SHARES * delta * dS:,.0f}; gamma term EUR {SHARES * 0.5 * gamma * dS**2:,.0f}")

# a simulated delta of the 50 call on 30 October, by bumping the spot with two random streams
n, spot, years, rate, vol = 200_000, b["spot"], b["years"], b["rate"], b["vol"]


def simulated_call(s, seed):
    z = np.random.default_rng(seed).standard_normal(n)
    terminal = s * np.exp((rate - vol**2 / 2) * years + vol * math.sqrt(years) * z)
    return math.exp(-rate * years) * np.maximum(terminal - CALL_K, 0).mean()


bump = 0.01 * spot
sim_delta = (simulated_call(spot + bump, bump_seed_up) - simulated_call(spot - bump, bump_seed_down)) / (2 * bump)
d1 = (math.log(spot / CALL_K) + (rate + vol**2 / 2) * years) / (vol * math.sqrt(years))
print(f"\nsimulated delta of the 50 call {sim_delta:.4f} against the formula's {norm.cdf(d1):.4f}")
