# Explore: the coverage's operating margins against their own history and their sector.
# Nothing here is graded.
from datetime import date

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

income = pd.read_csv("income_statement.csv")
balance = pd.read_csv("balance_sheet.csv")
securities = pd.read_csv("securities.csv").set_index("ticker")

coverage = securities[~securities["sector"].isin(["Financials", "Real Estate", "Utilities"])].index
margins = income[income["ticker"].isin(coverage)].copy()
margins["operating_margin"] = margins["operating_profit_m"] / margins["revenue_m"]
wide = margins.pivot(index="ticker", columns="fiscal_year", values="operating_margin")

changes = pd.DataFrame({"latest": wide[2025], "baseline": wide[[2021, 2022, 2023, 2024]].mean(axis=1)})
changes["own_change"] = changes["latest"] - changes["baseline"]
changes["sector"] = securities["sector"]
changes["sector_change"] = changes.groupby("sector")["own_change"].transform("median")
changes["relative_change"] = changes["own_change"] - changes["sector_change"]

print(changes.sort_values("relative_change", key=abs, ascending=False).head(6).round(4))
