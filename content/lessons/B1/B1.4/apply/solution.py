# Ingrid's question: daily_returns, portfolio_volatility, naive_volatility and correlation_heatmap.
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


def daily_returns(fund_prices, funds):
    """Simple daily returns from net asset values: dates (from the second) by funds, in the order given."""
    navs = fund_prices.pivot(index="date", columns="fund_id", values="nav")[funds]
    return navs.pct_change(fill_method=None).iloc[1:]


def portfolio_volatility(weights, returns):
    """Annualised volatility of the whole portfolio: sqrt(252 w' Sigma w), with the sample covariance."""
    w = np.asarray(weights, dtype=float)
    Sigma = returns.cov().to_numpy()
    return float(np.sqrt(w @ Sigma @ w * 252))


def naive_volatility(weights, returns):
    """The weighted sum of the funds' annualised volatilities: the risk if every pair moved in step."""
    w = np.asarray(weights, dtype=float)
    return float((w * returns.std(ddof=1).to_numpy()).sum() * np.sqrt(252))


def correlation_heatmap(returns):
    """The correlation matrix as a heatmap on a fixed -1 to 1 scale, centred on 0."""
    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    sns.heatmap(returns.corr(), vmin=-1, vmax=1, center=0, cmap="vlag", annot=True, fmt=".2f", square=True, ax=ax)
    ax.set_title("Correlation of daily returns, Nov 2023 to Oct 2026")
    ax.set_xlabel("")
    ax.set_ylabel("")
    return fig


fund_prices = pd.read_csv("fund_prices.csv")
funds = ["MWEI", "HAEF", "SGBE", "KGLD"]
weights = [0.40, 0.15, 0.35, 0.10]
returns = daily_returns(fund_prices, funds)
print("portfolio volatility:", round(portfolio_volatility(weights, returns), 4))
print("weighted sum of volatilities:", round(naive_volatility(weights, returns), 4))
correlation_heatmap(returns)
