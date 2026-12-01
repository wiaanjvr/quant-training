# Explore: Linnet Software, millions of US dollars. Nothing here is graded.
import pandas as pd

income = pd.read_csv("linnet_income_statement.csv").set_index("fiscal_year")
balance = pd.read_csv("linnet_balance_sheet.csv").set_index("fiscal_year")
cash_flow = pd.read_csv("linnet_cash_flow.csv").set_index("fiscal_year")

# Rebuild cash from operations from the other two statements (the indirect method)
working_capital = balance["receivables_m"] + balance["inventory_m"] - balance["payables_m"]
bridge = pd.DataFrame({
    "net_income": income["net_income_m"],
    "non_cash": income["depreciation_amortisation_m"] + income["impairment_m"],
    "working_capital": -working_capital.diff(),
}).dropna()
bridge["cash_from_operations"] = bridge.sum(axis=1)
bridge["reported"] = cash_flow["cash_from_operations_m"]
print(bridge.round(2).to_string())

print("\nFree cash flow:", cash_flow["free_cash_flow_m"].tolist())
print("Year-end cash:", balance["cash_m"].tolist())
