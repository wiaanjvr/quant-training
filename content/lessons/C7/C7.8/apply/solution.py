import math

import numpy as np
import pandas as pd
from scipy.stats import norm

TENORS = {"3M": 0.25, "6M": 0.5, "1Y": 1.0, "2Y": 2.0, "5Y": 5.0, "10Y": 10.0, "30Y": 30.0}
BASIS = {"USD": 360, "EUR": 360, "GBP": 365, "ZAR": 365}
FREQUENCY = {"USD": 2, "GBP": 2, "ZAR": 2, "EUR": 1}


def bootstrap_curve(quotes, currency):
    """C7.3's zero curve from seven quotes."""
    per_year, basis = FREQUENCY[currency], BASIS[currency]
    factors = {t: 1 / (1 + quotes[tenor] * t * 365 / basis) for tenor, t in (("3M", 0.25), ("6M", 0.5))}
    par_times = [TENORS[k] for k in ("1Y", "2Y", "5Y", "10Y", "30Y")]
    par_yields = [quotes[k] for k in ("1Y", "2Y", "5Y", "10Y", "30Y")]
    grid = [k / per_year for k in range(1, 30 * per_year + 1)]
    for n, t in enumerate(grid, start=1):
        if t < 1:
            continue
        coupon = float(np.interp(t, par_times, par_yields)) / per_year
        factors[t] = (1 - coupon * sum(factors[u] for u in grid[: n - 1])) / (1 + coupon)
    times = np.array(sorted(factors))
    return pd.DataFrame({"t": times, "discount_factor": [factors[t] for t in times]})


def discount_factor(curve, t):
    times = np.concatenate([[0.0], curve["t"].to_numpy()])
    logs = np.concatenate([[0.0], np.log(curve["discount_factor"].to_numpy())])
    last_forward = (logs[-2] - logs[-1]) / (times[-1] - times[-2])
    return float(np.exp(np.interp(t, times, logs) if t <= times[-1] else logs[-1] - last_forward * (t - times[-1])))


def historical_vol(prices, ticker, date, window=252):
    rows = prices[(prices["ticker"] == ticker) & (prices["date"] <= date)].sort_values("date")
    return float(np.log(rows["close"]).diff().dropna().iloc[-window:].std(ddof=1) * np.sqrt(252))


def zero_rate(curves, currency, date, years):
    day = curves[(curves["currency"] == currency) & (curves["date"] == date)]
    return -math.log(discount_factor(bootstrap_curve(dict(zip(day["tenor"], day["yield"])), currency), years)) / years


def black_scholes(kind, spot, strike, years, rate, vol):
    d1 = (math.log(spot / strike) + (rate + vol**2 / 2) * years) / (vol * math.sqrt(years))
    d2 = d1 - vol * math.sqrt(years)
    if kind == "call":
        return spot * norm.cdf(d1) - strike * math.exp(-rate * years) * norm.cdf(d2)
    return strike * math.exp(-rate * years) * norm.cdf(-d2) - spot * norm.cdf(-d1)


def greeks(kind, spot, strike, years, rate, vol):
    root = math.sqrt(years)
    d1 = (math.log(spot / strike) + (rate + vol**2 / 2) * years) / (vol * root)
    d2 = d1 - vol * root
    disc, density = math.exp(-rate * years), norm.pdf(d1)
    common = {"gamma": density / (spot * vol * root), "vega": spot * density * root}
    decay = -spot * density * vol / (2 * root)
    if kind == "call":
        return {"delta": norm.cdf(d1), **common, "theta": decay - rate * strike * disc * norm.cdf(d2),
                "rho": strike * years * disc * norm.cdf(d2)}
    return {"delta": -norm.cdf(-d1), **common, "theta": decay + rate * strike * disc * norm.cdf(-d2),
            "rho": -strike * years * disc * norm.cdf(-d2)}


def collar_marks(prices, curves, date, expiry, put_strike, call_strike):
    """Halcyon's collar per share on `date`: inputs, value and the position's Greeks (share + put - call)."""
    spot = float(prices[(prices["ticker"] == "HLD") & (prices["date"] == date)]["close"].iloc[0])
    years = (pd.Timestamp(expiry) - pd.Timestamp(date)).days / 365
    rate, vol = zero_rate(curves, "EUR", date, years), historical_vol(prices, "HLD", date)
    put, call = greeks("put", spot, put_strike, years, rate, vol), greeks("call", spot, call_strike, years, rate, vol)
    value = spot + black_scholes("put", spot, put_strike, years, rate, vol) - black_scholes("call", spot, call_strike, years, rate, vol)
    marks = {"spot": spot, "years": years, "rate": rate, "vol": vol, "value": value}
    marks.update({name: put[name] - call[name] + (1.0 if name == "delta" else 0.0) for name in put})
    return marks


def attribution(start, end, shares):
    """Taylor terms of the change in value, from the start's Greeks, in EUR on `shares` shares."""
    d_spot = end["spot"] - start["spot"]
    terms = {"delta": start["delta"] * d_spot,
             "gamma": 0.5 * start["gamma"] * d_spot**2,
             "vega": start["vega"] * (end["vol"] - start["vol"]),
             "theta": start["theta"] * (start["years"] - end["years"]),
             "rho": start["rho"] * (end["rate"] - start["rate"])}
    actual = end["value"] - start["value"]
    result = {name: shares * value for name, value in terms.items()}
    result.update(actual=shares * actual, residual=shares * (actual - sum(terms.values())), shares_alone=shares * d_spot)
    return result


prices = pd.read_csv("prices.csv")
curves = pd.read_csv("yield_curves.csv")
start = collar_marks(prices, curves, "2026-08-10", "2028-08-10", 32.0, 50.0)
end = collar_marks(prices, curves, "2026-10-30", "2028-08-10", 32.0, 50.0)
for name, euros in attribution(start, end, 1_500_000).items():
    print(f"{name:12} EUR {euros:>14,.0f}")
