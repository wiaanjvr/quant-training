# Explore: two prices that fell together. Nothing here is graded.
import numpy as np
import pandas as pd
from scipy import stats

prices = pd.read_csv("prices.csv", parse_dates=["date"])
stc = prices[prices["ticker"] == "STC"].set_index("date")["close"]            # Stanmore Construction, GBP
commodities = pd.read_csv("commodities.csv", parse_dates=["date"])
brent = commodities[commodities["commodity"] == "brent"].set_index("date")["price_usd"]
index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]

print(f"STC {stc.iloc[0]:.2f} to {stc.iloc[-1]:.2f} GBP; Brent {brent.iloc[0]:.2f} to {brent.iloc[-1]:.2f} USD")
print(f"the broker's correlation of price levels: {stc.corr(brent):.3f}")

stc_returns = stc.pct_change().dropna()
brent_returns = brent.pct_change().dropna()
index_returns = index.pct_change().dropna()
print(f"{len(stc_returns)} daily returns each; Spearman of the levels {stats.spearmanr(stc, brent).statistic:.3f}")
