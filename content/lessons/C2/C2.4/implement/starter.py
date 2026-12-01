import pandas as pd


def returns_table(income, balance):
    """DuPont factors, ROE, NOPAT, invested capital and ROIC for every company-year in both statements."""
    ...


def sector_medians(returns, securities, year, columns):
    """The median of each named column across each sector's companies, for one year."""
    ...


income = pd.read_csv("income_statement.csv")
balance = pd.read_csv("balance_sheet.csv")
securities = pd.read_csv("securities.csv")
