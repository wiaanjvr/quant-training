import pandas as pd

COLUMNS = ["ticker", "fiscal_year", "net_margin", "asset_turnover", "equity_multiplier", "roa", "roe",
           "tax_rate", "nopat", "invested_capital", "roic"]


def returns_table(income, balance):
    """DuPont factors, ROE, NOPAT, invested capital and ROIC for every company-year in both statements."""
    both = income.merge(balance, on=["ticker", "fiscal_year", "currency"], validate="one_to_one")
    both["net_margin"] = both["net_income_m"] / both["revenue_m"]
    both["asset_turnover"] = both["revenue_m"] / both["total_assets_m"]
    both["equity_multiplier"] = both["total_assets_m"] / both["total_equity_m"]
    both["roa"] = both["net_income_m"] / both["total_assets_m"]
    both["roe"] = both["net_income_m"] / both["total_equity_m"]
    both["tax_rate"] = (both["tax_expense_m"] / both["pre_tax_income_m"]).where(both["pre_tax_income_m"] > 0, 0.0)
    both["nopat"] = both["operating_profit_m"] * (1 - both["tax_rate"])
    both["invested_capital"] = (both["total_equity_m"] + both["short_term_debt_m"] + both["long_term_debt_m"]
                                - both["cash_m"])
    both["roic"] = both["nopat"] / both["invested_capital"]
    return both.sort_values(["ticker", "fiscal_year"]).reset_index(drop=True)[COLUMNS]


def sector_medians(returns, securities, year, columns):
    """The median of each named column across each sector's companies, for one year."""
    year_rows = returns[returns["fiscal_year"] == year].merge(
        securities[["ticker", "sector"]], on="ticker", how="left", validate="many_to_one")
    return year_rows.groupby("sector")[list(columns)].median().sort_index()


income = pd.read_csv("income_statement.csv")
balance = pd.read_csv("balance_sheet.csv")
securities = pd.read_csv("securities.csv")
returns = returns_table(income, balance)
print(returns[returns["ticker"].isin(["TMH", "MSG", "GRB"]) & (returns["fiscal_year"] == 2025)].round(4).to_string())
print(sector_medians(returns, securities, 2025, ["roe", "equity_multiplier", "roic"]).round(4).to_string())
