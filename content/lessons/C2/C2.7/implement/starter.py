import pandas as pd


def common_size(statement, base_column):
    """Every money column as a share of `base_column`, indexed by (ticker, fiscal_year)."""
    ...


def yearly_change(common, column):
    """Each company's change in `column` from its previous fiscal year; NaN for its first year."""
    ...


income = pd.read_csv("income_statement.csv")
balance = pd.read_csv("balance_sheet.csv")

margins = common_size(income, "revenue_m")
print(margins)
