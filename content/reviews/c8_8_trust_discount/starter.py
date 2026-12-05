import pandas as pd

# Camille's question: discount_reversion(nav, price), then CPIT's mean discount, phi and half-life.
funds = pd.read_csv("fund_prices.csv", parse_dates=["date"])
cpit = funds[funds["fund_id"] == "CPIT"].set_index("date")
