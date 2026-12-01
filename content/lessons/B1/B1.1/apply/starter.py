# Naledi's morning numbers: quantity_matrix, account_values, weights_at and holdings_returns.
import numpy as np
import pandas as pd

holdings = pd.read_csv("holdings.csv")
prices = pd.read_csv("prices.csv")
closes_table = prices.pivot(index="date", columns="ticker", values="close")
tickers = list(closes_table.columns)
closes = closes_table.to_numpy()          # shape (783, 60): one row per day, columns in tickers order
