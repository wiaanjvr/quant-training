# Explore: gold in the balanced portfolio. Nothing here is graded.
import numpy as np
import pandas as pd

prices = pd.read_csv("fund_prices.csv")
returns = prices.pivot(index="date", columns="fund_id", values="nav").sort_index().pct_change().iloc[1:]

balanced = 0.6 * returns["MWEI"] + 0.4 * returns["SGBE"]   # rebalanced to 60/40 every day
candidate = "KGLD"
w = 0.0                                                    # the mix's share in the candidate

mix = (1 - w) * balanced + w * returns[candidate]
print(f"balanced {balanced.std() * np.sqrt(252):.2%}, {candidate} {returns[candidate].std() * np.sqrt(252):.2%}, "
      f"correlation {balanced.corr(returns[candidate]):.3f}")
print(f"mix with {w:.0%} in {candidate}: volatility {mix.std() * np.sqrt(252):.2%}")
