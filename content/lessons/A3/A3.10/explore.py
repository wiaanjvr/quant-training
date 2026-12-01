# Explore: change the code, run, and look at the Plots tab. Nothing here is graded.
import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px
import seaborn as sns

fundamentals = pd.read_csv("fundamentals.csv")
securities = pd.read_csv("securities.csv").set_index("ticker")
prices = pd.read_csv("prices.csv", parse_dates=["date"])

# Trailing multiples: the latest close over the latest fiscal year's accounts.
close = prices[prices["date"] == prices["date"].max()].set_index("ticker")["close"]
fy = fundamentals[fundamentals["fiscal_year"] == fundamentals["fiscal_year"].max()].set_index("ticker")

table = securities[["name", "sector"]].copy()
market_cap = close * fy["shares_m"]
net_income = fy["net_income_m"]
pe = market_cap / net_income                    # naive: a loss gives a negative P/E
table["pe"] = pe

fig, ax = plt.subplots()
sns.histplot(table["pe"].dropna(), bins=15, ax=ax)
ax.set_xlabel("P/E (x)")
ax.set_title(f"Trailing P/E: {table['pe'].notna().sum()} companies")
print(table["pe"].describe().round(1))

# How five valuation characteristics move together across the sixty companies.
characteristics = pd.DataFrame(
    {
        "P/E": table["pe"],
        "P/B": market_cap / fy["total_equity_m"],
        "Dividend yield": fy["dividend_per_share"] / close,
        "ROE": net_income / fy["total_equity_m"],
        "Debt/equity": fy["total_debt_m"] / fy["total_equity_m"],
    }
)
fig_heat, ax_heat = plt.subplots()
sns.heatmap(characteristics.corr(), annot=True, fmt=".2f", ax=ax_heat)
ax_heat.set_title("Correlation across companies")
