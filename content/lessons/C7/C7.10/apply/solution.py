import math

import numpy as np
import pandas as pd
from scipy.stats import norm


def simulate_paths(spot, years, drift, vol, steps, n, rng):
    dt = years / steps
    increments = (drift - vol**2 / 2) * dt + vol * np.sqrt(dt) * rng.standard_normal((n, steps))
    return spot * np.exp(np.hstack([np.zeros((n, 1)), np.cumsum(increments, axis=1)]))


def price_and_delta(kind, spot, strike, years, rate, vol):
    d1 = (np.log(spot / strike) + (rate + vol**2 / 2) * years) / (vol * np.sqrt(years))
    d2 = d1 - vol * np.sqrt(years)
    if kind == "call":
        return spot * norm.cdf(d1) - strike * np.exp(-rate * years) * norm.cdf(d2), norm.cdf(d1)
    return strike * np.exp(-rate * years) * norm.cdf(-d2) - spot * norm.cdf(-d1), norm.cdf(d1) - 1


def delta_hedge_error(times, spots, kind, strike, rate, vol, every=1):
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
            cash, held = cash - (new - held) * paths[:, i], new
    payoff = np.maximum(paths[:, -1] - strike, 0.0) if kind == "call" else np.maximum(strike - paths[:, -1], 0.0)
    error = cash + held * paths[:, -1] - payoff
    return float(error[0]) if single else error


def error_table(times, paths, kind, strike, rate, vol, frequencies):
    """Mean and spread of the sold option's hedging error for each rebalancing interval."""
    premium = float(price_and_delta(kind, paths[0, 0], strike, times[-1], rate, vol)[0])
    rows = {}
    for every in frequencies:
        errors = delta_hedge_error(times, paths, kind, strike, rate, vol, every)
        rows[every] = {"mean": errors.mean(), "std": errors.std(ddof=1), "std_share": errors.std(ddof=1) / premium}
    return pd.DataFrame.from_dict(rows, orient="index")


def environment_path(market, start, end):
    """Times in years from `start` and index levels for the rows from start to end."""
    rows = market[(market["date"] >= start) & (market["date"] <= end)]
    times = ((pd.to_datetime(rows["date"]) - pd.Timestamp(start)).dt.days / 365).to_numpy()
    return times, rows["index"].to_numpy(dtype=float)


YEARS = 364 / 365
paths = simulate_paths(1139.57, YEARS, 0.06, 0.2659, 252, 2000, np.random.default_rng(20261201))
table = error_table(np.linspace(0, YEARS, 253), paths, "call", 1140.0, 0.033952, 0.2659, [1, 5, 21])
print(table.round(3))

found = {f"std_share_{name}": float(table.loc[every, "std_share"]) for name, every in (("daily", 1), ("weekly", 5), ("monthly", 21))}
for label, file in (("calm", "calm_bull_market.csv"), ("wild", "high_volatility_market.csv")):
    times, level = environment_path(pd.read_csv(file), "2023-11-01", "2024-10-31")
    strike = 0.9 * level[0]
    found[f"{label}_realised"] = float(np.diff(np.log(level)).std(ddof=1) * np.sqrt(252))
    premium = float(price_and_delta("put", level[0], strike, times[-1], 0.043636, 0.2190)[0])
    found[f"{label}_error_share"] = delta_hedge_error(times, level, "put", strike, 0.043636, 0.2190) / premium

FINDINGS = {**found, "seller_gains_when": "realised below implied"}
print(FINDINGS)
