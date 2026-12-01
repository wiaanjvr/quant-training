import pandas as pd


def per_share_table(income, balance, ticker):
    """Basic and year-end EPS, DPS, payout ratio and earnings cover by fiscal year."""
    ...


def diluted_eps(net_income, weighted_shares, options, strike, average_price):
    """Diluted EPS by the treasury stock method; equal to basic EPS for a loss."""
    ...


income = pd.read_csv("income_statement.csv")
balance = pd.read_csv("balance_sheet.csv")
print(income[income["ticker"] == "CDG"][["fiscal_year", "net_income_m", "shares_weighted_m", "eps_basic", "dividend_per_share"]])
