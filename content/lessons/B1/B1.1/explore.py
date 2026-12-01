# Explore: the holdings book as a matrix. Nothing here is graded.
import numpy as np
import pandas as pd

# The returns matrix X: one row per day, one column per ticker (T x n).
prices = pd.read_csv("prices.csv")
closes = prices.pivot(index="date", columns="ticker", values="close")
tickers = list(closes.columns)                                    # 60 tickers, sorted
X = closes.pct_change(fill_method=None).iloc[1:].to_numpy()        # shape (782, 60)

# The weights matrix W: one row per account, one column per ticker (m x n), zero where not held.
holdings = pd.read_csv("holdings.csv")
values = holdings.pivot(index="account_id", columns="ticker", values="market_value")
values = values.reindex(columns=tickers).fillna(0.0).to_numpy()   # shape (72, 60), columns in ticker order
W = values / values.sum(axis=1, keepdims=True)                    # each row sums to 1

r = X[-1]          # the last day's returns, one per ticker: shape (60,)
w = W[0]           # the first account's weights: shape (60,)

print("X", X.shape, "| W", W.shape, "| r", r.shape, "| w", w.shape)
print("First account's return on the last day:", round(float(w @ r), 6))
