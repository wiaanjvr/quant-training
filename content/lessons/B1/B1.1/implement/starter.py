import numpy as np
import pandas as pd


def dot(a, b):
    """The dot product of two vectors of the same length: the sum of a[j] * b[j]."""
    ...


def norm(v):
    """The Euclidean length of a vector."""
    ...


def matvec(M, v):
    """M (shape (m, n)) times v (shape (n,)): one dot product per row of M, shape (m,)."""
    ...


def combine(vectors, coefficients):
    """The linear combination sum_k coefficients[k] * vectors[k], where vectors has one vector per row."""
    ...


# Try your functions here. Run executes this file; Submit assesses the functions.
holdings = pd.read_csv("holdings.csv")
prices = pd.read_csv("prices.csv")
last = prices[prices["date"] == "2026-10-30"].set_index("ticker")["close"]
account = holdings[holdings["account_id"] == "ACC0026"]      # an Okafor Family Trust account, in EUR
q = account["quantity"].to_numpy(dtype=float)
p = last[account["ticker"]].to_numpy()
print("ACC0026 by your dot product:", dot(q, p))
print("ACC0026 by the custodian:   ", round(account["market_value"].sum(), 2))
