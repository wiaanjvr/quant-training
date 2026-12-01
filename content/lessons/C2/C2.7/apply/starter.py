# The three that moved most. Write profitability and movers to Tobias's specification.
import pandas as pd

income = pd.read_csv("income_statement.csv")
balance = pd.read_csv("balance_sheet.csv")
securities = pd.read_csv("securities.csv")
coverage = securities[~securities["sector"].isin(["Financials", "Real Estate", "Utilities"])]
