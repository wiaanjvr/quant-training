"""The firm's reviewed backtest engine (lesson C8.6, Implement; c8_definitions.md section 9)."""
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
