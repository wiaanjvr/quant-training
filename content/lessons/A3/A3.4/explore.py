# Explore: change the code, run, look at the output and the Variables panel.
# Nothing here is graded.
import pandas as pd

holdings = pd.read_csv("holdings.csv")      # account_id, ticker, quantity, average_cost, market_value
securities = pd.read_csv("securities.csv")  # ticker, name, sector, currency, listed, beta
fx_rates = pd.read_csv("fx_rates.csv")      # date, currency, usd_per_unit (no USD rows)

# Many holdings per ticker, one row per ticker in the master: many-to-one.
book = holdings.merge(
    securities[["ticker", "sector", "currency"]], on="ticker", how="left", validate="many_to_one"
)
print(len(holdings), "holdings in,", len(book), "rows out")
print(book.head())

print("\nRates rows per currency:")
print(fx_rates.groupby("currency").size())
