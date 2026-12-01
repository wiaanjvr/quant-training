import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

prices = pd.read_csv("prices.csv", parse_dates=["date"])
securities = pd.read_csv("securities.csv")


def sector_returns(prices, securities):
    """Daily simple returns by sector: the equal-weighted average of its companies' returns, in listing currency."""
    ...


def correlation_heatmap(returns):
    """Heatmap of the correlation matrix of the columns of `returns`, on a fixed -1 to +1 diverging scale."""
    ...


# Scratch area: Ingrid's heatmap.
print(prices.head())
