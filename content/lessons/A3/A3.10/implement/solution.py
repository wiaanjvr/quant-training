import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

fundamentals = pd.read_csv("fundamentals.csv")
securities = pd.read_csv("securities.csv")
prices = pd.read_csv("prices.csv", parse_dates=["date"])


def valuation_table(fundamentals, securities, prices):
    """Trailing P/E and EV/EBITDA for every company: the latest close over the latest fiscal year.

    Not meaningful (NaN): P/E where net income is zero or negative; EV/EBITDA where EBITDA is zero or
    negative, and for every Financial. EV is market cap plus total debt, because the data has no cash.
    """
    year = fundamentals["fiscal_year"].max()
    fy = fundamentals[fundamentals["fiscal_year"] == year].set_index("ticker")
    last_date = prices["date"].max()
    close = prices[prices["date"] == last_date].set_index("ticker")["close"]

    table = securities.set_index("ticker")[["name", "sector"]].copy()
    table["market_cap_m"] = close * fy["shares_m"]
    table["pe"] = (table["market_cap_m"] / fy["net_income_m"]).where(fy["net_income_m"] > 0)
    enterprise_value = table["market_cap_m"] + fy["total_debt_m"]
    meaningful = (fy["ebitda_m"] > 0) & (table["sector"] != "Financials")
    table["ev_ebitda"] = (enterprise_value / fy["ebitda_m"]).where(meaningful)
    return table


def distribution_chart(table, column, label):
    """A histogram of one multiple beside a box plot by sector with every company on top. Returns the Figure."""
    values = table[column].dropna()
    missing = int(table[column].isna().sum())
    fig, (left, right) = plt.subplots(1, 2, figsize=(12, 4.5))

    sns.histplot(values, bins=12, kde=True, ax=left)
    left.set_xlabel(label)
    left.set_title(f"{label}: {len(values)} companies, {missing} not meaningful")

    order = table.groupby("sector")[column].median().sort_values(ascending=False).index
    sns.boxplot(data=table, x=column, y="sector", order=order, showfliers=False, color="#C9A45C", ax=right)
    sns.stripplot(data=table, x=column, y="sector", order=order, color="#E9E3D5", size=4, ax=right)
    right.set_xlabel(label)
    right.set_ylabel("")
    right.set_title("By sector, highest median first")
    return fig


# Scratch area: Tobias's two charts.
table = valuation_table(fundamentals, securities, prices)
pe_chart = distribution_chart(table, "pe", "P/E (x)")
ev_chart = distribution_chart(table, "ev_ebitda", "EV/EBITDA (x)")
print(table.sort_values("pe").round(1).tail(8))
