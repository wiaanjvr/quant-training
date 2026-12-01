# Ingrid's question: sleeve_covariance, riskiest_combination, share_of_variance and as_portfolio.
import numpy as np
import pandas as pd

prices = pd.read_csv("prices.csv")
tickers = list(pd.read_csv("equity_sleeve.csv")["ticker"])
