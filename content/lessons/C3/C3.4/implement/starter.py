import pandas as pd


def historical_fcff(income, cash_flow, ticker):
    """Free cash flow to the firm by fiscal year, from the statements."""
    ...


def fcfe_from_fcff(fcff, interest_expense, tax_rate, net_borrowing):
    """Free cash flow to equity from free cash flow to the firm."""
    ...


# Scratch area: Blackwater Logistics, FY2021 to FY2025.
income = pd.read_csv("income_statement.csv")
cash_flow = pd.read_csv("cash_flow.csv")
