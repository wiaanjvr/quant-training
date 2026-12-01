import pandas as pd


def uhnw_by_adviser(clients, accounts):
    """For UHNW families: number of families and of their accounts per adviser, most accounts first."""
    ...


clients = pd.read_csv("clients.csv")
accounts = pd.read_csv("accounts.csv")
print(clients.head())
