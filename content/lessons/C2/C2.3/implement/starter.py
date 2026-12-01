import pandas as pd


def operating_cash_bridge(income, balance, ticker):
    """Net income to cash from operations, rebuilt from the income statement and two balance sheets."""
    ...


def free_cash_flow(cash_flow, ticker):
    """Cash from operations plus the (negative) investment in assets, per fiscal year."""
    ...


income = pd.read_csv("linnet_income_statement.csv")
balance = pd.read_csv("linnet_balance_sheet.csv")
cash_flow = pd.read_csv("linnet_cash_flow.csv")
print(cash_flow[["fiscal_year", "net_income_m", "cash_from_operations_m", "free_cash_flow_m"]])
