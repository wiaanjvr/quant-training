import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
index = pd.read_csv("index.csv", parse_dates=["date"], index_col="date")["level"]

WEIGHTS = {
    "ABE": 0.10, "ALD": 0.10, "BMH": 0.10, "BSA": 0.10, "EMW": 0.10,
    "FEL": 0.10, "IRA": 0.10, "LDR": 0.10, "NGB": 0.10, "TMH": 0.10,
}


def calendar_returns(levels):
    """Calendar-year returns as decimals, one row per year (an int), one column per column of levels.

    Each year runs from the last close of the year before to the last close of the year. The first year
    starts at the first close in the data and the last year ends at the last close, so both may be part years.
    """
    year_ends = levels.resample("YE").last()
    starts = pd.concat([levels.iloc[[0]], year_ends.iloc[:-1]])
    returns = year_ends.to_numpy() / starts.to_numpy() - 1
    return pd.DataFrame(returns, index=year_ends.index.year, columns=levels.columns)


def returns_bar_chart(returns, part_years=()):
    """Grouped bars of calendar-year returns in percent, labelled to one decimal place. Returns the Figure."""
    fig, ax = plt.subplots(figsize=(9, 4.5))
    positions = np.arange(len(returns))
    width = 0.8 / len(returns.columns)
    for number, column in enumerate(returns.columns):
        offset = (number - (len(returns.columns) - 1) / 2) * width
        bars = ax.bar(positions + offset, returns[column] * 100, width, label=column)
        ax.bar_label(bars, fmt="%.1f", padding=2)
    ax.axhline(0, linewidth=0.8, color="#6E7885")
    ax.set_xticks(positions)
    ax.set_xticklabels([f"{year}*" if year in part_years else str(year) for year in returns.index])
    ax.set_ylabel("Return (%)")
    ax.set_title("Calendar-year price returns in USD")
    ax.legend()
    if part_years:
        fig.text(0.01, 0.01, "* Part year: measured from the first close, or to the last close, in the data.", fontsize=8)
    return fig


# Scratch area: the Okafor Family Trust's review.
model = (100 * prices[list(WEIGHTS)] / prices[list(WEIGHTS)].iloc[0] * pd.Series(WEIGHTS)).sum(axis=1)
levels = pd.DataFrame({"Core Equity": model, "Index": index})
returns = calendar_returns(levels)
fig = returns_bar_chart(returns, part_years=(2023, 2026))
print((returns * 100).round(1))
