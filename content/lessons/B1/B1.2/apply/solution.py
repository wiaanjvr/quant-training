# Eleanor's look-through: holdings_matrix, position_matrix, look_through, and at least two test_ functions.
import numpy as np
import pandas as pd


def holdings_matrix(fund_holdings, funds, tickers):
    """H: each fund's published weight in each company, shape (len(funds), len(tickers)), zero where none."""
    table = fund_holdings.pivot(index="fund_id", columns="ticker", values="weight")
    return table.reindex(index=funds, columns=tickers).fillna(0.0).to_numpy(dtype=float)


def position_matrix(fund_positions, clients, funds):
    """F: each family's US dollars in each fund, shape (len(clients), len(funds)), zero where none."""
    table = fund_positions.pivot(index="client_id", columns="fund_id", values="value_usd")
    return table.reindex(index=clients, columns=funds).fillna(0.0).to_numpy(dtype=float)


def look_through(F, H):
    """Each family's dollars in each company: (clients x funds) @ (funds x tickers) = clients x tickers."""
    return F @ H


def test_look_through_adds_across_funds():
    F = np.array([[1_000_000.0, 2_000_000.0]])         # one family, two funds
    H = np.array([[0.05, 0.95], [0.02, 0.98]])        # two funds, two companies
    np.testing.assert_allclose(look_through(F, H), [[90_000.0, 2_910_000.0]])


def test_geared_fund_keeps_its_borrowing():
    F = np.array([[100.0, 0.0], [0.0, 50.0]])          # two families, one fund each
    H = np.array([[0.6, 0.6], [0.5, 0.0]])             # fund 0 holds 120% of its value
    np.testing.assert_allclose(look_through(F, H), [[60.0, 60.0], [25.0, 0.0]])


fund_positions = pd.read_csv("fund_positions.csv")
fund_holdings = pd.read_csv("fund_holdings.csv")
prices = pd.read_csv("prices.csv")
tickers = sorted(set(prices["ticker"]))
clients = sorted(set(fund_positions["client_id"]))
funds = sorted(set(fund_positions["fund_id"]) | set(fund_holdings["fund_id"]))

H = holdings_matrix(fund_holdings, funds, tickers)
F = position_matrix(fund_positions, clients, funds)
E = look_through(F, H)
for i, client in enumerate(clients):
    k = int(np.argmax(E[i]))
    print(client, "largest company exposure:", tickers[k], round(float(E[i, k]), 2), "| all companies:", round(float(E[i].sum()), 2))
test_look_through_adds_across_funds()
test_geared_fund_keeps_its_borrowing()
print("Both tests pass.")
