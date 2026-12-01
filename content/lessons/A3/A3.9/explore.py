# Explore: change the code, run, and look at the Plots tab. Nothing here is graded.
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
index = pd.read_csv("index.csv", parse_dates=["date"], index_col="date")["level"]

# The Core Equity model: ten US-listed shares, 10% each, bought on 1 November 2023 and held.
# Held without rebalancing, its growth of 100 is the average of its shares' growth of 100.
core = ["ABE", "ALD", "BMH", "BSA", "EMW", "FEL", "IRA", "LDR", "NGB", "TMH"]
model = (100 * prices[core] / prices[core].iloc[0]).mean(axis=1)
bench = 100 * index / index.iloc[0]

# The chart Eleanor sent back.
start = "2026-10-01"
fig, ax = plt.subplots()
ax.plot(model.loc[start:], label="Core Equity")
ax.plot(bench.loc[start:], label="Index")
ax.set_ylim(110, 117)
ax.set_title("Core Equity against the index")
ax.set_ylabel("Value of 100 invested (USD)")
ax.legend()

drawdown = model / model.cummax() - 1
print("Model's worst fall on daily closes:", f"{drawdown.min():.1%}")
print("Model and index at the end:", f"{model.iloc[-1]:.1f}", f"{bench.iloc[-1]:.1f}")

# Forty years of a fictional balanced mandate: about 7% a year, with good and bad years.
year_ends = pd.date_range("1986-12-31", periods=41, freq="YE")
rng = np.random.default_rng(7)
long_run = pd.Series(100 * np.cumprod(np.r_[1.0, 1 + rng.normal(0.07, 0.11, 40)]), index=year_ends)

fig2, ax2 = plt.subplots()
ax2.plot(long_run)
ax2.set_title("Forty years of the balanced mandate")
ax2.set_ylabel("Value of 100 invested")
