# Explore: products of matrices. Nothing here is graded.
import numpy as np
import pandas as pd

shear = np.array([[1.0, 1.0], [0.0, 1.0]])    # the widget's shear preset
scale = np.array([[2.0, 0.0], [0.0, 0.5]])    # the widget's scaling preset
v = np.array([1.0, 1.0])

print("shear @ v:", shear @ v)
print("scale @ v:", scale @ v)

# The firm's returns matrix X (days x tickers) and weights matrix W (accounts x tickers), as in B1.1.
prices = pd.read_csv("prices.csv")
closes = prices.pivot(index="date", columns="ticker", values="close")
tickers = list(closes.columns)
X = closes.pct_change(fill_method=None).iloc[1:].to_numpy()        # (782, 60)
values = pd.read_csv("holdings.csv").pivot(index="account_id", columns="ticker", values="market_value")
values = values.reindex(columns=tickers).fillna(0.0).to_numpy()
W = values / values.sum(axis=1, keepdims=True)                    # (72, 60)
print("X", X.shape, "| W", W.shape)
