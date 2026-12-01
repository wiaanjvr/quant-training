import pandas as pd


def multiples(income, balance, securities, close, fiscal_year=2025):
    """The multiples table: one row per security, eight float columns, NaN where a multiple is undefined."""
    ...


income = pd.read_csv("income_statement.csv")
balance = pd.read_csv("balance_sheet.csv")
securities = pd.read_csv("securities.csv")
prices = pd.read_csv("prices.csv", parse_dates=["date"])
close = prices.sort_values("date").groupby("ticker")["close"].last()

table = multiples(income, balance, securities, close)
print(table)
