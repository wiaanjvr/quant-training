import pandas as pd

SHARE_COUNTS = {"shares_weighted_m", "shares_year_end_m"}


def common_size(statement, base_column):
    """Every money column as a share of `base_column`, indexed by (ticker, fiscal_year)."""
    money = [c for c in statement.columns if c.endswith("_m") and c not in SHARE_COUNTS]
    table = statement.set_index(["ticker", "fiscal_year"]).sort_index()
    base = table[base_column].where(table[base_column] > 0)
    return table[money].div(base, axis=0)


def yearly_change(common, column):
    """Each company's change in `column` from its previous fiscal year; NaN for its first year."""
    ordered = common.sort_index()
    return ordered.groupby(level="ticker")[column].diff().rename(column)


income = pd.read_csv("income_statement.csv")
balance = pd.read_csv("balance_sheet.csv")

margins = common_size(income, "revenue_m")
assets = common_size(balance, "total_assets_m")
print(margins.loc["TMH", ["gross_profit_m", "operating_profit_m", "net_income_m"]].round(4))
print(yearly_change(assets, "inventory_m").loc["TMH"].round(4))
