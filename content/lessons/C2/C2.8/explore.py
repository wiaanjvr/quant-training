# Explore: profit, cash and the gap between them. Nothing here is graded.
import pandas as pd

income = pd.read_csv("income_statement.csv")
balance = pd.read_csv("balance_sheet.csv")
cash_flow = pd.read_csv("cash_flow.csv")

tmh_income = income[income["ticker"] == "TMH"].set_index("fiscal_year")
tmh_balance = balance[balance["ticker"] == "TMH"].set_index("fiscal_year")
tmh_cash = cash_flow[cash_flow["ticker"] == "TMH"].set_index("fiscal_year")

print("TMH net income and operating cash flow (USD m):")
print(pd.DataFrame({"net_income_m": tmh_income["net_income_m"], "cash_from_operations_m": tmh_cash["cash_from_operations_m"]}))
