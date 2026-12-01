# Naledi's morning numbers: quantity_matrix, account_values, weights_at and holdings_returns.
import numpy as np
import pandas as pd


def quantity_matrix(holdings, tickers):
    """(accounts, Q): account ids in ascending order and the shares held, shape (m, n), columns in tickers order."""
    accounts = sorted(set(holdings["account_id"]))
    table = holdings.pivot(index="account_id", columns="ticker", values="quantity")
    Q = table.reindex(index=accounts, columns=tickers).fillna(0.0).to_numpy(dtype=float)
    return accounts, Q


def account_values(Q, prices):
    """Each account's value at one vector of prices, in its own currency: Q times p, shape (m,)."""
    return Q @ prices


def weights_at(Q, prices):
    """Each account's weights at these prices, shape (m, n); every row sums to one."""
    held = Q * prices
    return held / held.sum(axis=1, keepdims=True)


def holdings_returns(Q, closes, t):
    """Each account's return from close t - 1 to close t, using the weights at the start of the day."""
    W = weights_at(Q, closes[t - 1])
    r = closes[t] / closes[t - 1] - 1
    return W @ r


holdings = pd.read_csv("holdings.csv")
prices = pd.read_csv("prices.csv")
closes_table = prices.pivot(index="date", columns="ticker", values="close")
tickers = list(closes_table.columns)
closes = closes_table.to_numpy()          # shape (783, 60): one row per day, columns in tickers order

accounts, Q = quantity_matrix(holdings, tickers)
values = account_values(Q, closes[-1])
print("Book value check, largest difference from the custodian:",
      round(float(np.abs(values - holdings.groupby("account_id")["market_value"].sum().to_numpy()).max()), 2))
last = holdings_returns(Q, closes, len(closes) - 1)
order = np.argsort(last)
print("Weakest accounts on", closes_table.index[-1], [(accounts[i], round(float(last[i]), 4)) for i in order[:3]])
print("Strongest:", [(accounts[i], round(float(last[i]), 4)) for i in order[-3:]])
