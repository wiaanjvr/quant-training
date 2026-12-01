import pandas as pd


def quality_metrics(income, balance, cash_flow, securities):
    """Accrual ratio, cash conversion and working-capital days by (ticker, fiscal_year)."""
    ...


income = pd.read_csv("income_statement.csv")
balance = pd.read_csv("balance_sheet.csv")
cash_flow = pd.read_csv("cash_flow.csv")
securities = pd.read_csv("securities.csv")

metrics = quality_metrics(income, balance, cash_flow, securities)
print(metrics)
