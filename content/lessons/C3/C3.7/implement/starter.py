import pandas as pd


def multiples_table(fundamentals, balance_sheet, securities, prices, fiscal_year, price_date):
    """FY multiples for every company at the closes of `price_date`, indexed by ticker."""
    ...


def peer_summary(table, peers, column):
    """Count, mean and median of `column` over the peers that have a meaningful value."""
    ...


def sector_medians(table):
    """Median EV/EBITDA, P/E and P/B by sector, over the companies with a meaningful value."""
    ...


fundamentals = pd.read_csv("fundamentals.csv")
balance_sheet = pd.read_csv("balance_sheet.csv")
securities = pd.read_csv("securities.csv")
prices = pd.read_csv("prices.csv")

print(fundamentals.head())
