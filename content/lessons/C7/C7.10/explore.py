# Explore: a delta hedge of a short index call, on simulated paths and on an alternative history. Not graded.
import math

import numpy as np
import pandas as pd
from scipy.stats import norm

spot, years, rate = 1139.57, 364 / 365, 0.033952
path_vol, hedge_vol, drift = 0.2659, 0.2659, 0.06     # the paths' volatility and the one the option is sold and hedged at
every = 1                                            # rebalance every `every` steps (252 steps in the year)
environment = "calm_bull"                            # an alternative history for the real-path test


def price_delta(kind, S, K, T, r, vol):
    d1 = (np.log(S / K) + (r + vol**2 / 2) * T) / (vol * np.sqrt(T))
    d2 = d1 - vol * np.sqrt(T)
    if kind == "call":
        return S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2), norm.cdf(d1)
    return K * np.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1), norm.cdf(d1) - 1


def hedge_error(times, paths, kind, K, r, vol, every):
    """Sell the option at its price, hold delta, rebalance every `every` rows; the cash left after paying the payoff."""
    T = times[-1]
    premium, held = price_delta(kind, paths[:, 0], K, T, r, vol)
    cash = premium - held * paths[:, 0]
    for i in range(1, len(times)):
        cash = cash * math.exp(r * (times[i] - times[i - 1]))
        if i < len(times) - 1 and i % every == 0:
            _, new = price_delta(kind, paths[:, i], K, T - times[i], r, vol)
            cash, held = cash - (new - held) * paths[:, i], new
    payoff = np.maximum(paths[:, -1] - K, 0) if kind == "call" else np.maximum(K - paths[:, -1], 0)
    return cash + held * paths[:, -1] - payoff


rng = np.random.default_rng(20261201)
steps, n = 252, 2000
z = rng.standard_normal((n, steps))
paths = spot * np.exp(np.hstack([np.zeros((n, 1)), np.cumsum((drift - path_vol**2 / 2) * years / steps
                                                              + path_vol * math.sqrt(years / steps) * z, axis=1)]))
times = np.linspace(0, years, steps + 1)
errors = hedge_error(times, paths, "call", 1140.0, rate, hedge_vol, every)
premium = price_delta("call", spot, 1140.0, years, rate, hedge_vol)[0]
print(f"simulated: premium {premium:.2f}; error mean {errors.mean():.2f}, standard deviation {errors.std(ddof=1):.2f} "
      f"({errors.std(ddof=1) / premium:.1%} of the premium), rebalancing every {every} step(s)")

# a one-year 90% put sold at last year's 21.90%, hedged daily, on an alternative history's first year
market = pd.read_csv(f"{environment}_market.csv")
market = market[market["date"] <= "2024-10-31"]
real_times = np.array([(pd.Timestamp(d) - pd.Timestamp(market["date"].iloc[0])).days / 365 for d in market["date"]])
level = market["index"].to_numpy()[None, :]
strike = 0.9 * level[0, 0]
error = hedge_error(real_times, level, "put", strike, 0.043636, 0.2190, 1)[0]
realised = np.diff(np.log(level[0])).std(ddof=1) * math.sqrt(252)
put_premium = price_delta("put", level[0, 0], strike, real_times[-1], 0.043636, 0.2190)[0]
print(f"{environment}: realised volatility {realised:.1%}; the seller's error {error:.2f} points, {error / put_premium:.0%} of the premium")
