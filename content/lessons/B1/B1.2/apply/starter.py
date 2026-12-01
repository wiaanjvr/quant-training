# Eleanor's look-through: holdings_matrix, position_matrix, look_through, and at least two test_ functions.
import numpy as np
import pandas as pd

fund_positions = pd.read_csv("fund_positions.csv")
fund_holdings = pd.read_csv("fund_holdings.csv")
prices = pd.read_csv("prices.csv")
tickers = sorted(set(prices["ticker"]))
clients = sorted(set(fund_positions["client_id"]))
funds = sorted(set(fund_positions["fund_id"]) | set(fund_holdings["fund_id"]))
