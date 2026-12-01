# Explore: one company's balance sheet beside its income statement, in millions of its listing currency.
# Nothing here is graded. Change things, run, and read the output.
import pandas as pd

balance = pd.read_csv("balance_sheet.csv")
income = pd.read_csv("income_statement.csv")

ticker = "MSG"
both = balance.merge(income, on=["ticker", "fiscal_year", "currency"], how="inner", validate="one_to_one")
company = both[both["ticker"] == ticker].set_index("fiscal_year")

company["working_capital"] = company["receivables_m"] + company["inventory_m"] - company["payables_m"]
company["net_debt"] = company["short_term_debt_m"] + company["long_term_debt_m"] - company["cash_m"]
company["net_debt_to_ebitda"] = company["net_debt"] / company["ebitda_m"]
company["interest_cover"] = company["operating_profit_m"] / company["interest_expense_m"]

print(ticker)
print(company[["working_capital", "net_debt", "net_debt_to_ebitda", "interest_cover"]].round(2))
