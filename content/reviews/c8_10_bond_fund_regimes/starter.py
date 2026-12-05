import pandas as pd

# Camille's client: returns_by_regime(nav, labels), then the bond fund SGBE's figures.
funds = pd.read_csv("fund_prices.csv", parse_dates=["date"])
sgbe = funds[funds["fund_id"] == "SGBE"].set_index("date")["nav"]
labels = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
