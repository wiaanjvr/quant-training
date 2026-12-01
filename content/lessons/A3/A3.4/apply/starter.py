import pandas as pd


def rates_as_at(fx_rates, date):
    """Dict of currency -> US dollars per unit on date, including USD. Raises ValueError if there are none."""
    ...


def family_book(holdings, securities, accounts, clients, rates):
    """One row per holding with its family, sector, currencies and value in the family's base currency."""
    ...


def currency_exposure(book):
    """One row per family and currency: client_id, currency, value_base, weight within the family."""
    ...


def outside_base(book, clients):
    """One row per family: client_id, name, base_currency, outside_weight; largest first."""
    ...


# Try your functions here. Run executes this file; Submit assesses the functions.
holdings = pd.read_csv("holdings.csv")
securities = pd.read_csv("securities.csv")
accounts = pd.read_csv("accounts.csv")
clients = pd.read_csv("clients.csv")
fx_rates = pd.read_csv("fx_rates.csv")
print(fx_rates.tail())
