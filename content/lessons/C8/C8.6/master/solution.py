"""Naledi's low-volatility rotation: month-end decisions, an execution lag, costs, and what the backtest can show."""
import numpy as np
import pandas as pd

from engine import backtest


def month_ends(index):
    """The last date in each calendar month of a DatetimeIndex."""
    dates = index.to_series()
    return pd.DatetimeIndex(dates.groupby([index.year, index.month]).max().to_numpy())


def low_vol_targets(prices, window=63, n=15):
    """At each month end, the n shares with the lowest trailing volatility of `window` daily returns, at 1/n each."""
    returns = prices.pct_change(fill_method=None)
    vol = returns.rolling(window).std()  # NaN unless all `window` returns are present
    rows = {}
    for day in month_ends(prices.index):
        if prices.index.get_loc(day) < window:
            continue
        chosen = vol.loc[day].dropna().sort_values(kind="stable").index[:n]
        row = pd.Series(0.0, index=prices.columns)
        row[chosen] = 1.0 / n
        rows[day] = row
    return pd.DataFrame(rows).T


def evaluate(prices, risk_free, lag=1, cost_bps=10.0):
    """Backtest the rotation from the day after its first decision; the engine's metrics."""
    targets = low_vol_targets(prices)
    returns = prices.pct_change(fill_method=None).iloc[1:]
    returns = returns[returns.index > targets.index[0]]
    result = backtest(targets, returns, cost_bps=cost_bps, lag=lag, risk_free=risk_free)
    return {k: result[k] for k in ("annual_return", "volatility", "sharpe", "max_drawdown", "average_turnover")}


prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
fx = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
fx["USD"] = 1.0
currency = pd.read_csv("securities.csv").set_index("ticker")["currency"]
usd = prices * fx.reindex(prices.index)[currency[prices.columns]].to_numpy()
curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
rf = curves[(curves["currency"] == "USD") & (curves["tenor"] == "3M")].set_index("date")["yield"] / 252

honest = evaluate(usd, rf, lag=1, cost_bps=10.0)
late = evaluate(usd, rf, lag=2, cost_bps=10.0)
free = evaluate(usd, rf, lag=1, cost_bps=0.0)

first = low_vol_targets(usd).index[0]
returns = usd.pct_change(fill_method=None).iloc[1:]
returns = returns[returns.index > first]
ends = month_ends(usd.index)
equal = pd.DataFrame(1 / 60, index=ends[ends >= first], columns=usd.columns)
bench = backtest(equal, returns, cost_bps=10.0, risk_free=rf)
days = len(returns)
se = np.sqrt((252 + honest["sharpe"] ** 2 / 2) / days)

FINDINGS = {
    **honest,
    "sharpe_lag2": late["sharpe"],
    "cost_drag": free["annual_return"] - honest["annual_return"],
    "benchmark_sharpe": bench["sharpe"],
    "sharpe_se": se,
    "lag_matters": bool(abs(late["sharpe"] - honest["sharpe"]) > se),
    "explanation": "Over these 33 months the rotation earned less than the equally weighted sixty shares with a lower "
                   "volatility; a day's delay moved its Sharpe ratio by far less than its standard error, so the signal "
                   "is slow and the lag does not matter, and nothing here forecasts how it will do.",
}

report = f"""# Low-volatility rotation: an honest backtest

## Method
At each month end the fifteen of the sixty shares with the lowest volatility of their last 63 daily US dollar returns
are held in equal weights. The decision uses closes up to that day, is traded at that close (lag 1) or the next
(lag 2), and pays 10 bps per unit traded. Cash earns the USD 3M yield / 252. The backtest runs from
{returns.index[0].date()} to {returns.index[-1].date()} ({days} days).

## Results
Compound return {honest['annual_return']:.4f} a year, volatility {honest['volatility']:.4f}, Sharpe ratio
{honest['sharpe']:.4f} (standard error about {se:.2f}), maximum drawdown {honest['max_drawdown']:.4f}, average turnover
{honest['average_turnover']:.4f} a day. Trading a day later gives a Sharpe ratio of {late['sharpe']:.4f}; costs took
{FINDINGS['cost_drag']:.4f} a year. The equally weighted sixty shares, rebalanced at the same month ends, had a Sharpe
ratio of {bench['sharpe']:.4f}.

## Limitations
This is one path of under three years on sixty shares of a simulated market, so every Sharpe ratio here has a
standard error near 0.6. The window, the fifteen shares and the 63 days were chosen once and not searched, but other
choices would give other numbers. Costs are a flat 10 bps, and nothing here is a forecast of future returns.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(report)
