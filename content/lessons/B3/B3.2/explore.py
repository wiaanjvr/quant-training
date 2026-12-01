# Explore: Ingrid's question on the firm's own data. Nothing here is graded.
import pandas as pd

index_level = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
funds = pd.read_csv("fund_prices.csv", parse_dates=["date"])
sgbe = funds[funds["fund_id"] == "SGBE"].set_index("date")["nav"]

equity_return = index_level.pct_change().iloc[1:]    # the first date has no return
bond_return = sgbe.pct_change().iloc[1:]

threshold = 0.0                                      # equities "fell" when the return is below this
equity_fell = equity_return < threshold
bond_fell = bond_return < 0

p_bond = bond_fell.mean()
p_bond_given_equity = (bond_fell & equity_fell).sum() / equity_fell.sum()

print(f"P(bond fell)                = {p_bond:.3f}, over {len(bond_fell)} days")
print(f"P(bond fell | equity fell)  = {p_bond_given_equity:.3f}, over {equity_fell.sum()} days")
