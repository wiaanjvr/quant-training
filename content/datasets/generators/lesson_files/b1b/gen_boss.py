"""B1.B1: the risk system's history of the forty sleeve names, with the gaps its vendor feed left.

Daily simple returns in local currency from v1/market/prices.csv, rounded to ten decimals, with NaN where
the feed failed. Feeds fail most when markets are busiest: during the two high-volatility spells, twelve
names each lose one block of four to nine days; outside them, eight names lose a single day each, and Halcyon
Data is missing for fifteen days around a trading suspension in the 2024 bear market.
"""
import numpy as np, pandas as pd
D = "/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/"
sleeve = pd.read_csv("/Users/wiaanjvr/Documents/quant-training/content/lessons/B1/B1.5/files/equity_sleeve.csv")
tickers = list(sleeve["ticker"])
P = pd.read_csv(D + "market/prices.csv").pivot(index="date", columns="ticker", values="close")[tickers]
R = P.pct_change(fill_method=None).iloc[1:].round(10)
regime = pd.read_csv(D + "market/regimes.csv").set_index("date")["regime"].reindex(R.index)
hv_dates = list(R.index[(regime == "high_volatility").to_numpy()])
rng = np.random.default_rng(20261201)
gappy = rng.choice(tickers, 12, replace=False)
for t in gappy:
    length = int(rng.integers(4, 10))
    start = int(rng.integers(0, len(hv_dates) - length))
    R.loc[hv_dates[start:start + length], t] = np.nan
others = [t for t in tickers if t not in gappy]
calm_dates = list(R.index[(regime != "high_volatility").to_numpy()])
for t in rng.choice(others, 8, replace=False):
    R.loc[calm_dates[int(rng.integers(0, len(calm_dates)))], t] = np.nan
R.loc["2024-03-04":"2024-03-22", "HLD"] = np.nan
R.index.name = "date"
out = "/Users/wiaanjvr/Documents/quant-training/content/lessons/B1/B1.B1/part1/files/"
import os; os.makedirs(out, exist_ok=True)
R.to_csv(out + "sleeve_history.csv", float_format="%.10f")
print("missing:", int(R.isna().sum().sum()), "names with gaps:", int((R.isna().sum() > 0).sum()), "gappy:", sorted(gappy))
