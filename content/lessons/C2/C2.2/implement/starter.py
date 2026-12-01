import pandas as pd


def leverage_table(balance, income):
    """Working capital, debt, net debt and leverage ratios for every company-year in both statements."""
    ...


balance = pd.read_csv("balance_sheet.csv")
income = pd.read_csv("income_statement.csv")
print(balance[balance["ticker"] == "MSG"])
