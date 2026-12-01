import pandas as pd

COLUMNS = ["ticker", "fiscal_year", "working_capital", "total_debt", "net_debt", "debt_to_equity",
           "net_debt_to_ebitda", "interest_cover"]


def leverage_table(balance, income):
    """Working capital, debt, net debt and leverage ratios for every company-year in both statements."""
    both = balance.merge(income, on=["ticker", "fiscal_year", "currency"], validate="one_to_one")   # inner: FY2020 drops out
    both["working_capital"] = both["receivables_m"] + both["inventory_m"] - both["payables_m"]
    both["total_debt"] = both["short_term_debt_m"] + both["long_term_debt_m"]
    both["net_debt"] = both["total_debt"] - both["cash_m"]
    both["debt_to_equity"] = both["total_debt"] / both["total_equity_m"]
    both["net_debt_to_ebitda"] = both["net_debt"] / both["ebitda_m"]
    both["interest_cover"] = both["operating_profit_m"] / both["interest_expense_m"]
    return both.sort_values(["ticker", "fiscal_year"]).reset_index(drop=True)[COLUMNS]


balance = pd.read_csv("balance_sheet.csv")
income = pd.read_csv("income_statement.csv")
table = leverage_table(balance, income)
print(table[table["ticker"] == "MSG"].round(2).to_string())
