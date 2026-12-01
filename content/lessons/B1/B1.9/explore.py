# Explore: the principal components of the forty names. Nothing here is graded.
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

tickers = list(pd.read_csv("equity_sleeve.csv")["ticker"])
closes = pd.read_csv("prices.csv").pivot(index="date", columns="ticker", values="close")[tickers]
returns = closes.pct_change(fill_method=None).iloc[1:]
X = returns.to_numpy()                                                   # (782, 40), local-currency returns
regime = pd.read_csv("regimes.csv").set_index("date")["regime"].reindex(returns.index).to_numpy()

centred = X - X.mean(axis=0)
U, s, Vt = np.linalg.svd(centred, full_matrices=False)
components = Vt.T * np.where(Vt.sum(axis=1) < 0, -1.0, 1.0)          # one column per component, loadings adding up to a positive number
variances = s**2 / (len(X) - 1)                       # the covariance matrix's eigenvalues, largest first
scores = centred @ components                         # each day's return along each component
print("first five component variances (daily):", variances[:5])
