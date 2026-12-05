import pandas as pd

# Dev's band rule: band_positions(premium, window, entry, exit), then the number of trades and days in the market.
funds = pd.read_csv("fund_prices.csv", parse_dates=["date"])
kgld = funds[funds["fund_id"] == "KGLD"].set_index("date")
premium = kgld["market_price"] / kgld["nav"] - 1
