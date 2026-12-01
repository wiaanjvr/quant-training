# Assessment: what did we know on the day?
# Write monitor_as_of and pe_as_known to Tobias's specification.
import pandas as pd

income = pd.read_csv("income_statement.csv")
balance = pd.read_csv("balance_sheet.csv")
securities = pd.read_csv("securities.csv")
prices = pd.read_csv("prices.csv", parse_dates=["date"])
coverage = securities[~securities["sector"].isin(["Financials", "Real Estate", "Utilities"])]
