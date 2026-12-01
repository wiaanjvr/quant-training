import csv

from vh import market
from vh.bonds import accrued_interest

ON = "2026-10-30"


def load_holdings(path):
    """The custodian's holdings: id, kind, currency and quantity (a float), in file order."""
    pass


def load_private(path):
    """The private fund's statements in date order, every figure but the date as a float."""
    pass


def value_book(holdings, private, on=ON, base="GBP"):
    """Every holding valued in its own currency and in base, with totals by kind and currency, and the stale ids."""
    pass


holdings = load_holdings("rademeyer_holdings.csv")
private = load_private("fynbos_statement.csv")
print(value_book(holdings, private))
