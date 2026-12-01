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
    table = securities.set_index("ticker")[["name", "sector"]].copy()
    # Pick the latest fiscal year and the latest close, then add market_cap_m, pe and ev_ebitda.
    return table


def distribution_chart(table, column, label):
    """A histogram of one multiple beside a box plot by sector with every company on top. Returns the Figure."""
    # Left: sns.histplot of the meaningful values with a KDE. Right: sns.boxplot and sns.stripplot by sector.
    return None


# Scratch area: Tobias's two charts.
table = valuation_table(fundamentals, securities, prices)
print(table.head())
