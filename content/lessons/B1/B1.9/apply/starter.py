# Eleanor's page: explained_table, scree_chart, market_check and leading_names.
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

tickers = list(pd.read_csv("equity_sleeve.csv")["ticker"])
closes = pd.read_csv("prices.csv").pivot(index="date", columns="ticker", values="close")[tickers]
returns = closes.pct_change(fill_method=None).iloc[1:]
index_returns = pd.read_csv("index.csv").set_index("date")["level"].pct_change().reindex(returns.index).to_numpy()
