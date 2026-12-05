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


# Part 2: risk and reward.
def annualised_covariance(returns, periods_per_year=252):
    """The sample covariance matrix (ddof=1) of the returns, annualised."""
    return returns.cov(ddof=1) * periods_per_year


def portfolio_volatility(weights, cov):
    """sqrt(w' Sigma w), with weights and covariance matched by label."""
    w = weights.reindex(cov.index).fillna(0.0).to_numpy(float)
    return float(np.sqrt(w @ cov.to_numpy(float) @ w))


def _excess(returns, risk_free):
    data = pd.concat([returns, risk_free], axis=1).dropna()
    return (data.iloc[:, 0] - data.iloc[:, 1]).to_numpy(float)


def sharpe(returns, risk_free):
    """Mean daily excess return over its sample standard deviation, times the square root of 252."""
    excess = _excess(returns, risk_free)
    return float(excess.mean() / excess.std(ddof=1) * np.sqrt(252))


def sortino(returns, risk_free):
    """Mean daily excess return over the downside deviation (root mean square of the negative excess returns, over all
    days), times the square root of 252."""
    excess = _excess(returns, risk_free)
    downside = np.sqrt(np.mean(np.minimum(excess, 0.0) ** 2))
    return float(excess.mean() / downside * np.sqrt(252))


def _active(returns, benchmark):
    data = pd.concat([returns, benchmark], axis=1).dropna()
    return (data.iloc[:, 0] - data.iloc[:, 1]).to_numpy(float)


def tracking_error(returns, benchmark):
    """The sample standard deviation of daily active returns, times the square root of 252."""
    return float(_active(returns, benchmark).std(ddof=1) * np.sqrt(252))


def information_ratio(returns, benchmark):
    """Mean daily active return over its sample standard deviation, times the square root of 252."""
    active = _active(returns, benchmark)
    return float(active.mean() / active.std(ddof=1) * np.sqrt(252))


def max_drawdown(returns):
    """The deepest fall of the growth of 1 from its running peak, the starting 1 included; 0.0 if it never falls."""
    growth = np.cumprod(1 + np.asarray(returns, dtype=float))
    peak = np.maximum.accumulate(np.r_[1.0, growth])[1:]
    return float(min((growth / peak - 1).min(), 0.0))


def sharpe_interval(returns, risk_free, block, resamples, level, rng):
    """Percentile interval for the Sharpe ratio from a circular block bootstrap of the daily excess returns."""
    excess = _excess(returns, risk_free)
    n = len(excess)
    k = -(-n // block)
    starts = rng.integers(0, n, size=(resamples, k))
    positions = ((starts[:, :, None] + np.arange(block)) % n).reshape(resamples, k * block)[:, :n]
    samples = excess[positions]
    ratios = samples.mean(axis=1) / samples.std(axis=1, ddof=1) * np.sqrt(252)
    low, high = np.quantile(ratios, [(1 - level) / 2, (1 + level) / 2])
    return float(low), float(high)


nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
fx_rates = pd.read_csv("fx_rates.csv", parse_dates=["date"])
curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
rf = curves[(curves["currency"] == "USD") & (curves["tenor"] == "3M")].set_index("date")["yield"] / 252
index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change().dropna()
flagship = pd.Series({"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10})
model = portfolio_returns(base_returns(nav[list(flagship.index)], fx_rates, "USD"), flagship, month_ends(nav.index))
low, high = sharpe_interval(model, rf, 21, 2000, 0.90, np.random.default_rng(20261201))
print(f"Sharpe {sharpe(model, rf):.3f} (90% interval {low:.2f} to {high:.2f}), Sortino {sortino(model, rf):.3f}")
print(f"tracking error {tracking_error(model, index):.4f}, information ratio {information_ratio(model, index):.3f}, "
      f"maximum drawdown {max_drawdown(model):.4f}")
