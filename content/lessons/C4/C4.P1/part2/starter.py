# Part 1 (reference): returns.
import numpy as np
import pandas as pd


def log_returns(prices):
    """Daily log returns ln(P_t / P_{t-1}), from the second date."""
    return np.log(prices / prices.shift(1)).iloc[1:]


def portfolio_returns(returns, targets, rebalance_dates):
    """Daily returns of a portfolio whose weights drift with its holdings and are reset to target on rebalance dates."""
    targets = targets.reindex(returns.columns).fillna(0.0).to_numpy(float)
    rebalance = set(pd.DatetimeIndex(rebalance_dates))
    weights, out = targets.copy(), []
    for date, r in zip(returns.index, returns.to_numpy(float)):
        day = float(weights @ r)
        out.append(day)
        weights = weights * (1 + r) / (1 + day)
        if date in rebalance:
            weights = targets.copy()
    return pd.Series(out, index=returns.index, name="portfolio")


def contributions(returns, targets, rebalance_dates):
    """Each holding's gain over the period as a share of the starting value; they add up to the compound return."""
    targets = targets.reindex(returns.columns).fillna(0.0).to_numpy(float)
    rebalance = set(pd.DatetimeIndex(rebalance_dates))
    weights, growth, total = targets.copy(), 1.0, np.zeros(len(targets))
    for date, r in zip(returns.index, returns.to_numpy(float)):
        day = float(weights @ r)
        total += growth * weights * r
        growth *= 1 + day
        weights = weights * (1 + r) / (1 + day)
        if date in rebalance:
            weights = targets.copy()
    return pd.Series(total, index=returns.columns)


def base_returns(nav, fx_rates, base):
    """Each fund's daily return in the base currency: its dollar return compounded with the base price of a dollar."""
    rates = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
    dollar_in_base = 1.0 / rates[base].reindex(nav.index)
    growth = (nav / nav.shift(1)).mul(dollar_in_base / dollar_in_base.shift(1), axis=0)
    return (growth - 1).iloc[1:]


def time_weighted_return(values, flows):
    """Cumulative time-weighted return: each day's flow arrives at the close and earns nothing that day."""
    factors = (values - flows) / values.shift(1)
    return float(factors.iloc[1:].prod() - 1)


def month_ends(dates):
    """The last date of each calendar month that appears in `dates`."""
    dates = pd.DatetimeIndex(dates)
    return list(pd.Series(dates, index=dates).groupby([dates.year, dates.month]).max())


# Part 2: annualised_covariance, portfolio_volatility, sharpe, sortino, tracking_error, information_ratio,
# max_drawdown and sharpe_interval.
