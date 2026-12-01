import numpy as np
import pandas as pd

TRADING_DAYS = 252   # the market convention for annualising, whatever this calendar happens to hold


def daily_returns(wide):
    """Simple daily returns as decimals, first date dropped; a missing price gives a missing return."""
    return wide.pct_change(fill_method=None).iloc[1:]


def rolling_volatility(returns, window=63):
    """Annualised volatility over the trailing `window` days: rolling sample std times sqrt(252)."""
    # rolling(window) needs a full window by default, so the first window - 1 dates are NaN
    return returns.rolling(window).std() * np.sqrt(TRADING_DAYS)


def growth_of_100(returns):
    """Value of 100 invested at the close before the first return, after each day."""
    return 100 * (1 + returns).cumprod()


def drawdowns(values):
    """Fall from the highest value so far, as a negative decimal (0.0 at a new high)."""
    return values / values.cummax() - 1


def risk_table(wide, window=63):
    """One row per ticker: total_return, volatility, latest_volatility, max_drawdown."""
    returns = daily_returns(wide)
    table = pd.DataFrame(
        {
            "total_return": wide.iloc[-1] / wide.iloc[0] - 1,
            "volatility": returns.std() * np.sqrt(TRADING_DAYS),
            "latest_volatility": rolling_volatility(returns, window).iloc[-1],
            "max_drawdown": drawdowns(wide).min(),
        }
    )
    return table.sort_index()


# Scratch area: the wide table of closes, as you built it in the previous challenge.
prices = pd.read_csv("prices.csv", parse_dates=["date"])
wide = prices.pivot(index="date", columns="ticker", values="close").sort_index()
table = risk_table(wide)
print(table.sort_values("latest_volatility", ascending=False).head(10).round(4))
