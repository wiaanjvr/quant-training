import matplotlib.pyplot as plt
import pandas as pd

prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
index = pd.read_csv("index.csv", parse_dates=["date"], index_col="date")["level"]

# The Core Equity model: ten US-listed shares, 10% each, bought on 1 November 2023 and held.
WEIGHTS = {
    "ABE": 0.10, "ALD": 0.10, "BMH": 0.10, "BSA": 0.10, "EMW": 0.10,
    "FEL": 0.10, "IRA": 0.10, "LDR": 0.10, "NGB": 0.10, "TMH": 0.10,
}


def growth_of_100(levels):
    """Rebase a Series or DataFrame of levels so that its first row is exactly 100."""
    # Divide every row by the first row and multiply by 100.
    return levels


def drawdown(levels):
    """Fall from the running peak as a decimal: 0.0 at each new high, negative otherwise."""
    # Compare each level with the highest level so far (cummax).
    return levels


def committee_chart(growth, drawdowns):
    """Two panels on one date axis: growth of 100 above, drawdown in percent below. Returns the Figure."""
    fig, (top, bottom) = plt.subplots(2, 1, sharex=True, figsize=(9, 6), height_ratios=[2, 1])
    # Top: one line per column of growth, a reference line at 100, a title, a y label and a legend.
    # Bottom: one line per column of drawdowns in percent, the first one shaded down to zero, a y label.
    return None


# Scratch area: the model held since 1 November 2023, beside the index.
model = (growth_of_100(prices[list(WEIGHTS)]) * pd.Series(WEIGHTS)).sum(axis=1)
growth = pd.DataFrame({"Core Equity": model, "Index": growth_of_100(index)})
drawdowns = drawdown(growth)
fig = committee_chart(growth, drawdowns)

print("Growth of 100 at the end:", growth.iloc[-1].round(1).to_dict())
