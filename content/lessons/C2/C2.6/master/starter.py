# Assessment: cheap against whom?
# Write relative_value to Tobias's specification.
import pandas as pd

income = pd.read_csv("income_statement.csv")
balance = pd.read_csv("balance_sheet.csv")
securities = pd.read_csv("securities.csv")
prices = pd.read_csv("prices.csv", parse_dates=["date"])
close = prices.sort_values("date").groupby("ticker")["close"].last()
