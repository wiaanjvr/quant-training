# Explore: the bank's index quotes, run backwards to implied volatility. Nothing here is graded.
import math

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm

sheets = {"2025": pd.read_csv("index_quotes_2025.csv"), "2026": pd.read_csv("index_quotes_2026.csv")}
spot = {"2025": 1211.80, "2026": 1139.57}            # the universe index on 30 October
years_2025, years_2026 = 365 / 365, 364 / 365       # to 30 October 2026 and 29 October 2027
rate_2025, rate_2026 = 0.043636, 0.033952           # USD zero rates to expiry, continuously compounded (C7.3)
window = 252                                        # days of log returns for realised volatility


def black_scholes(kind, S, K, T, r, vol):
    d1 = (math.log(S / K) + (r + vol**2 / 2) * T) / (vol * math.sqrt(T))
    d2 = d1 - vol * math.sqrt(T)
    if kind == "call":
        return S * norm.cdf(d1) - K * math.exp(-r * T) * norm.cdf(d2)
    return K * math.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)


def implied_vol(price, kind, S, K, T, r):
    """The volatility at which Black-Scholes gives `price`, refusing prices outside the no-arbitrage bounds."""
    low = max(S - K * math.exp(-r * T), 0.0) if kind == "call" else max(K * math.exp(-r * T) - S, 0.0)
    high = S if kind == "call" else K * math.exp(-r * T)
    if not low < price < high:
        raise ValueError(f"{kind} at {price} is outside its no-arbitrage bounds ({low:.2f}, {high:.2f})")
    return brentq(lambda v: black_scholes(kind, S, K, T, r, v) - price, 1e-6, 5.0)


inputs = {"2025": (spot["2025"], years_2025, rate_2025), "2026": (spot["2026"], years_2026, rate_2026)}
fig, ax = plt.subplots()
for year, sheet in sheets.items():
    S, T, r = inputs[year]
    vols = [implied_vol(p, k, S, K, T, r) for p, k, K in zip(sheet["price"], sheet["kind"], sheet["strike"])]
    sheets[year] = sheet.assign(vol=vols)
    ax.plot(sheet["strike"] / S, vols, marker="o", label=f"30 October {year}")
    print(year, " ".join(f"{K / S:.0%}:{v:.1%}" for K, v in zip(sheet["strike"], vols)))
ax.set_title("Implied volatility of one-year index options, by strike as a share of the index")
ax.legend()
plt.show()

index = pd.read_csv("index.csv").set_index("date")["level"]
for day in ("2025-10-30", "2026-10-30"):
    log_returns = np.log(index.loc[:day]).diff().dropna().iloc[-window:]
    print(f"realised volatility to {day} over {window} days: {log_returns.std(ddof=1) * np.sqrt(252):.1%}")
