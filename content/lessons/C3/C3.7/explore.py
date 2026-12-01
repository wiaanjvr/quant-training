# Explore: FY2025 multiples for the universe at the closes of 30 October 2026.
# Nothing here is graded.

import pandas as pd

fundamentals = pd.read_csv("fundamentals.csv")
securities = pd.read_csv("securities.csv").set_index("ticker")
prices = pd.read_csv("prices.csv")
balance_sheet = pd.read_csv("balance_sheet.csv")

fy = fundamentals[fundamentals["fiscal_year"] == 2025].set_index("ticker")
cash = balance_sheet[balance_sheet["fiscal_year"] == 2025].set_index("ticker")["cash_m"]
close = prices[prices["date"] == "2026-10-30"].set_index("ticker")["close"]

table = pd.DataFrame({"sector": securities["sector"], "currency": securities["currency"]})
table["market_cap_m"] = close * fy["shares_m"]
table["enterprise_value_m"] = table["market_cap_m"] + fy["total_debt_m"] - cash
meaningful = (fy["ebitda_m"] > 0) & (table["sector"] != "Financials")
table["ev_ebitda"] = (table["enterprise_value_m"] / fy["ebitda_m"]).where(meaningful)
table["pe"] = (table["market_cap_m"] / fy["net_income_m"]).where(fy["net_income_m"] > 0)

broker_peers = ["ASE", "CFA", "FLM", "VRC"]
print(table.loc[["BKL"] + broker_peers, ["sector", "currency", "ev_ebitda", "pe"]].round(2))
print("Broker's peer mean EV/EBITDA:", round(table.loc[broker_peers, "ev_ebitda"].mean(), 2))
print("Blackwater:", round(table.loc["BKL", "ev_ebitda"], 2))
