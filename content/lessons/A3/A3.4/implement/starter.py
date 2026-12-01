import pandas as pd


def attach_securities(holdings, securities):
    """Holdings with the sector and currency of each ticker from the security master, one row per holding."""
    return None


def unmatched_tickers(holdings, securities):
    """Sorted list of the tickers held that are missing from the security master, each once."""
    return []


def sector_weights(book):
    """One row per account and sector: account_id, sector, market_value, weight within the account."""
    return None


def concentrated(weights, limit):
    """Rows of weights with a weight above limit, largest first."""
    return None


# Try your functions here. Run executes this file; Submit assesses the functions.
holdings = pd.read_csv("holdings.csv")
securities = pd.read_csv("securities.csv")
print(holdings.head())
print(securities.head())
