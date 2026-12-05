# Parts 1 and 2 (reference): returns, risk and reward.
import matplotlib.pyplot as plt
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


# Part 3: the pack.
MODELS = {
    "cautious": ({"MWEI": 0.30, "SGBE": 0.60, "KGLD": 0.10}, "2023-11-01"),
    "income": ({"MWEI": 0.40, "SGBE": 0.55, "KGLD": 0.05}, "2026-02-02"),
    "balanced": ({"MWEI": 0.55, "SGBE": 0.35, "KGLD": 0.10}, "2023-11-01"),
    "growth": ({"MWEI": 0.85, "SGBE": 0.10, "KGLD": 0.05}, "2023-11-01"),
    "flagship": ({"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10}, "2023-11-01"),
}


def model_series(model, base, nav, fx_rates, curves, index_levels):
    """The model's daily returns in the base currency from the day after launch, its holdings' returns, the base
    currency's daily risk-free return, and the index's return in the base currency."""
    targets, launch = MODELS[model]
    targets = pd.Series(targets)
    held = nav.loc[nav.index >= pd.Timestamp(launch), list(targets.index)]
    holdings = base_returns(held, fx_rates, base)
    returns = portfolio_returns(holdings, targets, month_ends(nav.index))
    rows = curves[(curves["currency"] == base) & (curves["tenor"] == "3M")]
    risk_free = rows.set_index("date")["yield"].sort_index() / 252
    index = base_returns(index_levels.to_frame("index"), fx_rates, base)["index"]
    return returns, holdings, targets, risk_free, index


def analytics_pack(model, base, nav, fx_rates, curves, index_levels, rng):
    """Every figure of the firm's standard pack for one model portfolio in one client's currency."""
    returns, holdings, targets, risk_free, index = model_series(model, base, nav, fx_rates, curves, index_levels)
    total = float((1 + returns).prod() - 1)
    low, high = sharpe_interval(returns, risk_free, 21, 2000, 0.90, rng)
    return {
        "total_return": total,
        "annual_return": (1 + total) ** (252 / len(returns)) - 1,
        "volatility": float(returns.std(ddof=1) * np.sqrt(252)),
        "sharpe": sharpe(returns, risk_free),
        "sharpe_low": low,
        "sharpe_high": high,
        "sortino": sortino(returns, risk_free),
        "tracking_error": tracking_error(returns, index),
        "information_ratio": information_ratio(returns, index),
        "max_drawdown": max_drawdown(returns),
        "contributions": contributions(holdings, targets, month_ends(nav.index)).to_dict(),
    }


def pack_chart(model, base, nav, fx_rates, curves, index_levels):
    """Four panels: growth of 1 against the index, drawdown, rolling volatility, contributions."""
    returns, holdings, targets, risk_free, index = model_series(model, base, nav, fx_rates, curves, index_levels)
    growth = (1 + returns).cumprod()
    benchmark = (1 + index.reindex(returns.index)).cumprod()
    fig, axes = plt.subplots(2, 2, figsize=(11, 7))
    axes[0, 0].plot(growth.index, growth, label=model)
    axes[0, 0].plot(benchmark.index, benchmark, label="index", alpha=0.7)
    axes[0, 0].legend()
    axes[0, 0].set_title(f"Growth of 1 in {base}")
    axes[0, 1].fill_between(growth.index, growth / np.maximum.accumulate(np.r_[1.0, growth.to_numpy()])[1:] - 1, 0)
    axes[0, 1].set_title("Drawdown")
    axes[1, 0].plot(returns.index, returns.rolling(63).std() * np.sqrt(252))
    axes[1, 0].set_title("Rolling 63-day volatility, annualised")
    parts = contributions(holdings, targets, month_ends(nav.index))
    axes[1, 1].bar(parts.index, parts.to_numpy())
    axes[1, 1].set_title("Contributions to the compound return")
    fig.suptitle(f"{model} model portfolio, {base}")
    fig.tight_layout()
    return fig


nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
fx_rates = pd.read_csv("fx_rates.csv", parse_dates=["date"])
curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
index_levels = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
for model, base in (("flagship", "USD"), ("cautious", "ZAR")):
    pack = analytics_pack(model, base, nav, fx_rates, curves, index_levels, np.random.default_rng(20261201))
    print(model, base, {key: round(value, 4) if isinstance(value, float) else value for key, value in pack.items()})
figure = pack_chart("flagship", "USD", nav, fx_rates, curves, index_levels)
