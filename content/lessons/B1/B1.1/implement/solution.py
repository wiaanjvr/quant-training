import numpy as np
import pandas as pd


def dot(a, b):
    """The dot product of two vectors of the same length: the sum of a[j] * b[j]."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if len(a) != len(b):
        raise ValueError(f"vectors of lengths {len(a)} and {len(b)} have no dot product")
    total = 0.0
    for j in range(len(a)):
        total += a[j] * b[j]
    return total


def norm(v):
    """The Euclidean length of a vector."""
    return dot(v, v) ** 0.5


def matvec(M, v):
    """M (shape (m, n)) times v (shape (n,)): one dot product per row of M, shape (m,)."""
    M, v = np.asarray(M, dtype=float), np.asarray(v, dtype=float)
    if M.shape[1] != len(v):
        raise ValueError(f"a matrix with {M.shape[1]} columns cannot multiply a vector of length {len(v)}")
    result = np.zeros(M.shape[0])
    for i in range(M.shape[0]):
        result[i] = dot(M[i], v)
    return result


def combine(vectors, coefficients):
    """The linear combination sum_k coefficients[k] * vectors[k], where vectors has one vector per row."""
    vectors, coefficients = np.asarray(vectors, dtype=float), np.asarray(coefficients, dtype=float)
    if vectors.shape[0] != len(coefficients):
        raise ValueError(f"{vectors.shape[0]} vectors but {len(coefficients)} coefficients")
    total = np.zeros(vectors.shape[1])
    for k in range(len(coefficients)):
        total = total + coefficients[k] * vectors[k]
    return total


# Try your functions here. Run executes this file; Submit assesses the functions.
holdings = pd.read_csv("holdings.csv")
prices = pd.read_csv("prices.csv")
last = prices[prices["date"] == "2026-10-30"].set_index("ticker")["close"]
account = holdings[holdings["account_id"] == "ACC0026"]      # an Okafor Family Trust account, in EUR
q = account["quantity"].to_numpy(dtype=float)
p = last[account["ticker"]].to_numpy()
print("ACC0026 by your dot product:", round(dot(q, p), 2))
print("ACC0026 by the custodian:   ", round(account["market_value"].sum(), 2))
