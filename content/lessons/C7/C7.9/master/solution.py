import math

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm


def black_scholes(kind, spot, strike, years, rate, vol):
    d1 = (math.log(spot / strike) + (rate + vol**2 / 2) * years) / (vol * math.sqrt(years))
    d2 = d1 - vol * math.sqrt(years)
    if kind == "call":
        return spot * norm.cdf(d1) - strike * math.exp(-rate * years) * norm.cdf(d2)
    return strike * math.exp(-rate * years) * norm.cdf(-d2) - spot * norm.cdf(-d1)


def bounds(kind, spot, strike, years, rate):
    cash = strike * math.exp(-rate * years)
    return (max(spot - cash, 0.0), spot) if kind == "call" else (max(cash - spot, 0.0), cash)


def implied_smile(quotes, spot, years, rate):
    """Implied volatilities of the quotes that have one, by strike; quotes on or outside their bounds are left out."""
    rows = []
    for strike, kind, price in zip(quotes["strike"], quotes["kind"], quotes["price"]):
        low, high = bounds(kind, spot, strike, years, rate)
        if not low < price < high:
            continue
        vol = brentq(lambda v: black_scholes(kind, spot, strike, years, rate, v) - price, 1e-6, 5.0, xtol=1e-14)
        rows.append({"strike": float(strike), "kind": kind, "price": float(price), "vol": vol})
    return pd.DataFrame(rows).set_index("strike").sort_index()


def vol_at(smile, strike):
    """Straight-line interpolation of implied volatility in strike, inside the quoted range only."""
    strikes = smile.index.to_numpy(dtype=float)
    if not strikes[0] <= strike <= strikes[-1]:
        raise ValueError(f"strike {strike} is outside the quoted range {strikes[0]} to {strikes[-1]}")
    return float(np.interp(strike, strikes, smile["vol"].to_numpy()))


SPOT, YEARS, RATE = 1139.57, 364 / 365, 0.033952
quotes = pd.read_csv("index_quotes_dirty.csv")
smile = implied_smile(quotes, SPOT, YEARS, RATE)
vol_1000, atm = vol_at(smile, 1000.0), vol_at(smile, 1140.0)
put_1000 = black_scholes("put", SPOT, 1000.0, YEARS, RATE, vol_1000)
flat = black_scholes("put", SPOT, 1000.0, YEARS, RATE, atm)

FINDINGS = {
    "rejected_count": len(quotes) - len(smile),
    "vol_1000": vol_1000,
    "put_1000": put_1000,
    "atm_vol": atm,
    "flat_put_1000": flat,
    "skew_premium": put_1000 - flat,
    "implied_is_forecast": False,
    "explanation": "The 1,000 put costs about 39% more at its own volatility than one volatility would charge: the market "
                   "prices a fall as more likely and protection against it as dearer, which is not a forecast of a fall.",
}
print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in FINDINGS.items()})
