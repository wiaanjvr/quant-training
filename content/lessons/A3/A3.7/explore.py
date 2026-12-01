# Explore: change the code, run, look at the output and the Variables panel.
# Nothing here is graded.
import numpy as np
import pandas as pd

# The vendor's feed for the past year: one row per share per day.
feed = pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"])
closes = feed.pivot(index="date", columns="ticker", values="close")
returns = closes / closes.shift(1) - 1          # decimals; a missing close leaves a missing return

sbt = returns["SBT"]                            # Sable Therapeutics, a year of daily returns
print("SBT mean daily return:  ", round(sbt.mean(), 4))
print("SBT median daily return:", round(sbt.median(), 4))
print("SBT standard deviation: ", round(sbt.std(), 4))
print("SBT's largest moves, in size:")
print(sbt.abs().nlargest(3).round(4))

# November's delivery, the one that reached the Brandt report.
november = pd.read_csv("vendor_feed_2026-11.csv", parse_dates=["date"])
nov_closes = november.pivot(index="date", columns="ticker", values="close")
print()
print(nov_closes.loc["2026-11-16":"2026-11-20", ["QLN", "CFA"]])
