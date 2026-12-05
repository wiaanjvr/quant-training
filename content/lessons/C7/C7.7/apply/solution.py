import math

import numpy as np
import pandas as pd
from scipy.stats import norm

TENORS = {"3M": 0.25, "6M": 0.5, "1Y": 1.0, "2Y": 2.0, "5Y": 5.0, "10Y": 10.0, "30Y": 30.0}
BASIS = {"USD": 360, "EUR": 360, "GBP": 365, "ZAR": 365}
FREQUENCY = {"USD": 2, "GBP": 2, "ZAR": 2, "EUR": 1}


def bootstrap_curve(quotes, currency):
    """Discount factors and continuously compounded zero rates on the money-market points and the coupon grid (C7.3)."""
    per_year, basis = FREQUENCY[currency], BASIS[currency]
    factors = {t: 1 / (1 + quotes[tenor] * t * 365 / basis) for tenor, t in (("3M", 0.25), ("6M", 0.5))}
    par_times = [TENORS[k] for k in ("1Y", "2Y", "5Y", "10Y", "30Y")]
    par_yields = [quotes[k] for k in ("1Y", "2Y", "5Y", "10Y", "30Y")]
    grid = [k / per_year for k in range(1, 30 * per_year + 1)]
    for n, t in enumerate(grid, start=1):
        if t < 1:
            continue
        coupon = float(np.interp(t, par_times, par_yields)) / per_year
        earlier = sum(factors[u] for u in grid[: n - 1])
        factors[t] = (1 - coupon * earlier) / (1 + coupon)
    times = np.array(sorted(factors))
    dfs = np.array([factors[t] for t in times])
    return pd.DataFrame({"t": times, "discount_factor": dfs, "zero_rate": -np.log(dfs) / times})


def discount_factor(curve, t):
    """Log-linear discount factors, P(0) = 1, the last forward extended (C7.3)."""
    times = np.concatenate([[0.0], curve["t"].to_numpy()])
    logs = np.concatenate([[0.0], np.log(curve["discount_factor"].to_numpy())])
    t = np.asarray(t, dtype=float)
    last_forward = (logs[-2] - logs[-1]) / (times[-1] - times[-2])
    result = np.exp(np.where(t <= times[-1], np.interp(t, times, logs), logs[-1] - last_forward * (t - times[-1])))
    return float(result) if result.ndim == 0 else result


def black_scholes(kind, spot, strike, years, rate, vol, income=0.0):
    d1 = (math.log(spot / strike) + (rate - income + vol**2 / 2) * years) / (vol * math.sqrt(years))
    d2 = d1 - vol * math.sqrt(years)
    if kind == "call":
        return spot * math.exp(-income * years) * norm.cdf(d1) - strike * math.exp(-rate * years) * norm.cdf(d2)
    if kind == "put":
        return strike * math.exp(-rate * years) * norm.cdf(-d2) - spot * math.exp(-income * years) * norm.cdf(-d1)
    raise ValueError(f"unknown option kind {kind!r}")


def historical_vol(prices, ticker, date, window=252):
    """Sample standard deviation of the last `window` daily log returns to `date`, annualised with sqrt(252)."""
    rows = prices[(prices["ticker"] == ticker) & (prices["date"] <= date)].sort_values("date")
    log_returns = np.log(rows["close"]).diff().dropna()
    return float(log_returns.iloc[-window:].std(ddof=1) * np.sqrt(252))


def zero_rate(curves, currency, date, years):
    """Continuously compounded zero rate at `years` off that day's bootstrapped curve."""
    day = curves[(curves["currency"] == currency) & (curves["date"] == date)]
    curve = bootstrap_curve(dict(zip(day["tenor"], day["yield"])), currency)
    return float(-np.log(discount_factor(curve, years)) / years)


def leg_values(prices, curves, ticker, currency, date, expiry, legs):
    """Black-Scholes values per share on `date` from the close, historical volatility and zero rate of that day."""
    spot = float(prices[(prices["ticker"] == ticker) & (prices["date"] == date)]["close"].iloc[0])
    years = (pd.Timestamp(expiry) - pd.Timestamp(date)).days / 365
    vol = historical_vol(prices, ticker, date)
    rate = zero_rate(curves, currency, date, years)
    return [black_scholes(kind, spot, strike, years, rate, vol) for kind, strike in legs]


prices = pd.read_csv("prices.csv")
curves = pd.read_csv("yield_curves.csv")
bank = pd.read_csv("bank_quotes.csv").set_index("strike")
DATE, EXPIRY, SHARES = "2026-08-10", "2028-08-10", 1_500_000
put, call = leg_values(prices, curves, "HLD", "EUR", DATE, EXPIRY, [("put", 32.0), ("call", 48.0)])
FINDINGS = {
    "vol": historical_vol(prices, "HLD", DATE),
    "rate": zero_rate(curves, "EUR", DATE, 731 / 365),
    "put": put,
    "call": call,
    "transfer": SHARES * (call - put),
    "bank_transfer": SHARES * (bank.loc[48.0, "call"] - bank.loc[32.0, "put"]),
}
print(f"32 put: ours {put:.2f}, bank {bank.loc[32.0, 'put']:.2f};  48 call: ours {call:.2f}, bank {bank.loc[48.0, 'call']:.2f}")
print(f"Isobel gives away EUR {FINDINGS['transfer']:,.0f} at our values, EUR {FINDINGS['bank_transfer']:,.0f} at the bank's")
