# Explore: the riskiest direction in the equity sleeve. Nothing here is graded.
import numpy as np
import pandas as pd

sleeve = pd.read_csv("equity_sleeve.csv")
tickers = list(sleeve["ticker"])                                       # the forty names
prices = pd.read_csv("prices.csv").pivot(index="date", columns="ticker", values="close")
X = prices[tickers].pct_change(fill_method=None).iloc[1:].to_numpy()  # (782, 40), local-currency returns
Sigma = np.cov(X, rowvar=False)                                       # (40, 40), daily, ddof=1

# Power iteration: multiply by Sigma and rescale, again and again.
rng = np.random.default_rng(20261201)
v = rng.normal(size=len(tickers))
v = v / np.linalg.norm(v)
iterations = 3
for _ in range(iterations):
    v = Sigma @ v
    v = v / np.linalg.norm(v)
estimate = v @ Sigma @ v                                              # the Rayleigh quotient of a unit vector

values, vectors = np.linalg.eigh(Sigma)                               # ascending order
print("power iteration after", iterations, "steps:", estimate)
print("largest eigenvalue from eigh:  ", values[-1])
