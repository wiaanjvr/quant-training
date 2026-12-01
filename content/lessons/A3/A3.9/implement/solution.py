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
    return 100 * levels / levels.iloc[0]


def drawdown(levels):
    """Fall from the running peak as a decimal: 0.0 at each new high, negative otherwise."""
    return levels / levels.cummax() - 1


def committee_chart(growth, drawdowns):
    """Two panels on one date axis: growth of 100 above, drawdown in percent below. Returns the Figure."""
    fig, (top, bottom) = plt.subplots(2, 1, sharex=True, figsize=(9, 6), height_ratios=[2, 1])

    for column in growth.columns:
        top.plot(growth.index, growth[column], label=column)
    top.axhline(100, linewidth=0.8, color="#6E7885")
    top.set_title("Growth of 100, price return in USD")
    top.set_ylabel("Value of 100 invested (USD)")
    top.legend()

    for column in drawdowns.columns:
        bottom.plot(drawdowns.index, drawdowns[column] * 100, label=column)
    first = drawdowns.columns[0]
    bottom.fill_between(drawdowns.index, drawdowns[first] * 100, 0, alpha=0.3)
    bottom.set_ylabel("Drawdown (%)")
    return fig


# Scratch area: the model held since 1 November 2023, beside the index.
model = (growth_of_100(prices[list(WEIGHTS)]) * pd.Series(WEIGHTS)).sum(axis=1)
growth = pd.DataFrame({"Core Equity": model, "Index": growth_of_100(index)})
drawdowns = drawdown(growth)
fig = committee_chart(growth, drawdowns)

print("Growth of 100 at the end:", growth.iloc[-1].round(1).to_dict())
print("Worst drawdown:", (drawdowns.min() * 100).round(1).to_dict())
