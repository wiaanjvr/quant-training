import math

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm


def black_scholes(kind, spot, strike, years, rate, vol, income=0.0):
    d1 = (math.log(spot / strike) + (rate - income + vol**2 / 2) * years) / (vol * math.sqrt(years))
    d2 = d1 - vol * math.sqrt(years)
    if kind == "call":
        return spot * math.exp(-income * years) * norm.cdf(d1) - strike * math.exp(-rate * years) * norm.cdf(d2)
    return strike * math.exp(-rate * years) * norm.cdf(-d2) - spot * math.exp(-income * years) * norm.cdf(-d1)


def implied_vol(price, kind, spot, strike, years, rate, income=0.0):
    share, cash = spot * math.exp(-income * years), strike * math.exp(-rate * years)
    low, high = (max(share - cash, 0.0), share) if kind == "call" else (max(cash - share, 0.0), cash)
    if not low < price < high:
        raise ValueError(f"a {kind} price of {price} is outside its no-arbitrage bounds")
    return brentq(lambda v: black_scholes(kind, spot, strike, years, rate, v, income) - price, 1e-6, 5.0, xtol=1e-14)


def smile(quotes, spot, years, rate):
    """Implied volatility of every quote on a sheet, indexed by strike."""
    vols = [implied_vol(p, k, spot, K, years, rate) for p, k, K in zip(quotes["price"], quotes["kind"], quotes["strike"])]
    return pd.DataFrame({"kind": quotes["kind"].to_numpy(), "price": quotes["price"].to_numpy(),
                         "moneyness": quotes["strike"].to_numpy() / spot, "vol": vols}, index=quotes["strike"].to_numpy())


def vol_near(curve, level):
    """The implied volatility at the strike nearest `level`."""
    return float(curve.loc[(curve.index.to_series() - level).abs().idxmin(), "vol"])


def realised(levels, date, window=252):
    log_returns = np.log(levels.loc[:date]).diff().dropna().iloc[-window:]
    return float(log_returns.std(ddof=1) * np.sqrt(252))


SHEETS = {2025: ("index_quotes_2025.csv", 1211.80, 365 / 365, 0.043636, "2025-10-30"),
          2026: ("index_quotes_2026.csv", 1139.57, 364 / 365, 0.033952, "2026-10-30")}
levels = pd.read_csv("index.csv").set_index("date")["level"]
smiles, found = {}, {}
for year, (file, spot, years, rate, date) in SHEETS.items():
    smiles[year] = smile(pd.read_csv(file), spot, years, rate)
    found[f"vol_90_{year}"] = vol_near(smiles[year], 0.9 * spot)
    found[f"atm_{year}"] = vol_near(smiles[year], spot)
    found[f"skew_{year}"] = found[f"vol_90_{year}"] - vol_near(smiles[year], 1.1 * spot)
    found[f"realised_{year}"] = realised(levels, date)

repriced = black_scholes("put", 1139.57, 1026.0, 364 / 365, 0.033952, found["vol_90_2025"]) / 1139.57
FINDINGS = {**found, "repriced_put": repriced, "share_from_volatility": (0.06 - repriced) / (0.06 - 0.03),
            "market_forecasts_a_fall": False}
print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in FINDINGS.items()})

fig, ax = plt.subplots()
for year, curve in smiles.items():
    ax.plot(curve["moneyness"], curve["vol"], marker="o", label=f"30 October {year}")
ax.set_title("One-year implied volatility of the universe index, by moneyness")
ax.set_xlabel("strike / index")
ax.legend()
plt.show()
