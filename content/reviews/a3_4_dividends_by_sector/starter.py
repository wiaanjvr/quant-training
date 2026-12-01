import pandas as pd


def dividends_by_sector(transactions, securities, year):
    """Dividends received in year, totalled by currency and sector, largest first within each currency."""
    ...


transactions = pd.read_csv("transactions.csv")
securities = pd.read_csv("securities.csv")
print(transactions.head())
