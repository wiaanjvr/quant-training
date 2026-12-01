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
    """Calendar-year returns as decimals, one row per year (an int), one column per column of levels."""
    ...


def returns_bar_chart(returns, part_years=()):
    """Grouped bars of calendar-year returns in percent, labelled to one decimal place. Returns the Figure."""
    ...


# Scratch area: the Okafor Family Trust's review. The model's growth of 100 beside the index level.
model = (100 * prices[list(WEIGHTS)] / prices[list(WEIGHTS)].iloc[0] * pd.Series(WEIGHTS)).sum(axis=1)
levels = pd.DataFrame({"Core Equity": model, "Index": index})
print(levels.tail())
