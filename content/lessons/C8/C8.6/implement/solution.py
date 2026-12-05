import numpy as np
import pandas as pd


def backtest(weights, returns, cost_bps=0.0, lag=1, risk_free=None, periods_per_year=252):
    """Event-ordered backtest: decision-dated targets, drift between trades, costs on |target - drifted|, cash at risk_free."""
    r = returns.fillna(0.0).to_numpy(dtype=float)
    dates = returns.index
    targets = weights.reindex(columns=returns.columns).fillna(0.0)
    # A target decided on d takes effect on the first row dated after d, or lag - 1 rows later; the last decision wins.
    rows = dates.searchsorted(targets.index, side="right") + (lag - 1)
    effective = {}
    for row, target in zip(rows, targets.to_numpy(dtype=float)):
        if row < len(dates):
            effective[int(row)] = target
    rf = np.zeros(len(dates)) if risk_free is None else pd.Series(risk_free).reindex(dates).fillna(0.0).to_numpy(dtype=float)

    w = np.zeros(r.shape[1])
    gross, net, turnover = np.zeros(len(dates)), np.zeros(len(dates)), np.zeros(len(dates))
    held, trades = np.zeros_like(r), np.zeros_like(r)
    for t in range(len(dates)):
        if t in effective:
            trades[t] = effective[t] - w
            turnover[t] = np.abs(trades[t]).sum()
            w = effective[t].copy()
        held[t] = w
        gross[t] = w @ r[t] + (1.0 - w.sum()) * rf[t]
        net[t] = gross[t] - turnover[t] * cost_bps / 1e4
        w = w * (1.0 + r[t]) / (1.0 + net[t]) if 1.0 + net[t] > 0 else np.zeros_like(w)

    gross, net, turnover = (pd.Series(x, index=dates) for x in (gross, net, turnover))
    excess = net - pd.Series(rf, index=dates)
    growth = (1.0 + net).cumprod()
    return {
        "gross": gross, "net": net, "turnover": turnover,
        "held": pd.DataFrame(held, index=dates, columns=returns.columns),
        "trades": pd.DataFrame(trades, index=dates, columns=returns.columns),
        "annual_return": growth.iloc[-1] ** (periods_per_year / len(net)) - 1,
        "volatility": net.std(ddof=1) * np.sqrt(periods_per_year),
        "sharpe": excess.mean() / excess.std(ddof=1) * np.sqrt(periods_per_year),
        "max_drawdown": (growth / growth.cummax() - 1).min(),
        "average_turnover": turnover.mean(),
    }


def _tiny():
    """Two assets over three days: a known answer worked out by hand."""
    dates = pd.to_datetime(["2026-01-05", "2026-01-06", "2026-01-07"])
    returns = pd.DataFrame({"A": [0.10, 0.00, 0.05], "B": [0.00, 0.10, -0.05]}, index=dates)
    weights = pd.DataFrame({"A": [0.5], "B": [0.5]}, index=pd.to_datetime(["2026-01-02"]))
    return weights, returns


# Tests: run them with test_target_earns_the_next_row() and so on, or let the checks run them.
def test_target_earns_the_next_row():
    weights, returns = _tiny()
    weights.index = pd.to_datetime(["2026-01-05"])  # decided at the first row's close: earns the second row only
    result = backtest(weights, returns)
    assert result["gross"].iloc[0] == 0.0
    assert abs(result["gross"].iloc[1] - 0.05) < 1e-12


def test_weights_drift_between_trades():
    weights, returns = _tiny()
    result = backtest(weights, returns)
    # after day 1 the half in A grew by 10%: weights 0.55/1.05 and 0.5/1.05
    assert abs(result["held"]["A"].iloc[1] - 0.55 / 1.05) < 1e-12
    assert abs(result["gross"].iloc[1] - 0.05 / 1.05) < 1e-12


def test_costs_on_the_change_from_drifted_weights():
    weights, returns = _tiny()
    again = pd.DataFrame({"A": [0.5], "B": [0.5]}, index=pd.to_datetime(["2026-01-05"]))
    result = backtest(pd.concat([weights, again]), returns, cost_bps=100)
    # day 1: buying from cash costs 1.0 x 1%, so net is 0.04 and the holdings drift to 0.55/1.04 and 0.50/1.04
    turnover = abs(0.5 - 0.55 / 1.04) + abs(0.5 - 0.50 / 1.04)
    assert abs(result["turnover"].iloc[0] - 1.0) < 1e-12
    assert abs(result["turnover"].iloc[1] - turnover) < 1e-12
    assert abs(result["net"].iloc[1] - (result["gross"].iloc[1] - turnover * 0.01)) < 1e-12


prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
fx = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
fx["USD"] = 1.0
currency = pd.read_csv("securities.csv").set_index("ticker")["currency"]
usd = prices * fx.reindex(prices.index)[currency[prices.columns]].to_numpy()
returns = usd.pct_change(fill_method=None).iloc[1:]
curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
rf = curves[(curves["currency"] == "USD") & (curves["tenor"] == "3M")].set_index("date")["yield"] / 252

month_ends = returns.index.to_series().groupby([returns.index.year, returns.index.month]).max()
targets = pd.DataFrame(1 / 60, index=pd.DatetimeIndex(month_ends.to_numpy()), columns=returns.columns)
result = backtest(targets, returns, cost_bps=10, risk_free=rf)
print(f"Equal-weighted sixty shares, rebalanced monthly, 10 bps: compound {result['annual_return']:.4f} a year, "
      f"volatility {result['volatility']:.4f}, Sharpe {result['sharpe']:.3f}, maximum drawdown {result['max_drawdown']:.4f}, "
      f"average turnover {result['average_turnover']:.4f} a day")
