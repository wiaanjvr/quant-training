# Assessment: Ingrid's sector scenarios.
import numpy as np
import pandas as pd


def sector_matrix(securities, tickers):
    """(sectors, S): every sector in alphabetical order, and S (n x k) with a 1 at each ticker's sector."""
    sector_of = dict(zip(securities["ticker"], securities["sector"]))
    sectors = sorted(set(securities["sector"]))
    S = np.zeros((len(tickers), len(sectors)))
    for j, ticker in enumerate(tickers):
        S[j, sectors.index(sector_of[ticker])] = 1.0
    return sectors, S


def shock_vector(scenario, sectors):
    """A scenario dictionary as a vector in the order of sectors; unknown sector names are refused."""
    unknown = [name for name in scenario if name not in sectors]
    if unknown:
        raise ValueError(f"unknown sectors in the scenario: {unknown}")
    return np.array([scenario.get(name, 0.0) for name in sectors], dtype=float)


def scenario_pnl(Q, prices, S, shocks):
    """Each account's profit or loss in its own currency: Q times (prices times S @ shocks)."""
    ticker_returns = S @ shocks              # (n, k) @ (k,): every ticker's scenario return
    return Q @ (prices * ticker_returns)     # (m, n) @ (n,): every account's change in value


holdings = pd.read_csv("holdings.csv")
securities = pd.read_csv("securities.csv")
prices_table = pd.read_csv("prices.csv").pivot(index="date", columns="ticker", values="close")
tickers = list(prices_table.columns)
last = prices_table.iloc[-1].to_numpy()
accounts = sorted(set(holdings["account_id"]))
Q = (holdings.pivot(index="account_id", columns="ticker", values="quantity")
     .reindex(index=accounts, columns=tickers).fillna(0.0).to_numpy())

sectors, S = sector_matrix(securities, tickers)
shocks = shock_vector({"Energy": -0.15, "Materials": -0.08, "Utilities": 0.02}, sectors)
pnl = scenario_pnl(Q, last, S, shocks)
print("ACC0027, in GBP:", round(float(pnl[accounts.index("ACC0027")]), 2))
