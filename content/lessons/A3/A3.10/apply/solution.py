import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

prices = pd.read_csv("prices.csv", parse_dates=["date"])
securities = pd.read_csv("securities.csv")


def sector_returns(prices, securities):
    """Daily simple returns by sector: the equal-weighted average of its companies' returns, in listing currency.

    Dates as the index (the first date has no return and is left out), one column per sector, alphabetical.
    """
    closes = prices.pivot(index="date", columns="ticker", values="close").sort_index()
    returns = closes.pct_change().iloc[1:]
    sectors = securities.set_index("ticker")["sector"]
    by_sector = returns.T.groupby(sectors.reindex(returns.columns)).mean().T
    return by_sector[sorted(by_sector.columns)]


def correlation_heatmap(returns):
    """Heatmap of the correlation matrix of the columns of `returns`, on a fixed -1 to +1 diverging scale."""
    corr = returns.corr()
    fig, ax = plt.subplots(figsize=(9, 7.5))
    sns.heatmap(corr, vmin=-1, vmax=1, center=0, cmap="vlag", annot=True, fmt=".2f", square=True, ax=ax,
                cbar_kws={"label": "Correlation of daily returns"})
    ax.set_title("How the sectors move together: daily returns, Nov 2023 to Oct 2026")
    ax.set_xlabel("")
    ax.set_ylabel("")
    return fig


# Scratch area: Ingrid's heatmap.
returns = sector_returns(prices, securities)
fig = correlation_heatmap(returns)
print(returns.shape)
