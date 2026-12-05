import numpy as np
import pandas as pd

from engine import backtest
from regimes import regime_indicators


def switch_weights(levels, vol_window=21, trend_window=63, vol_limit=0.20):
    """Hold the index (1) after a close without a stress flag, cash (0) after a close with one."""
    flags = regime_indicators(levels, vol_window, trend_window, vol_limit)["stress"]
    return pd.DataFrame({"INDEX": 1.0 - flags.astype(float)})


levels = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
labels = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
rf = curves[(curves["currency"] == "USD") & (curves["tenor"] == "3M")].set_index("date")["yield"] / 252

returns = levels.pct_change().iloc[1:]
by_label = returns.groupby(labels.reindex(returns.index)).mean() * 252
flags = regime_indicators(levels)["stress"]
next_day = returns.reindex(flags.index).shift(-1)          # the return earned after each close

weights = switch_weights(levels)
window = returns[returns.index > weights.index[0]].to_frame("INDEX")
switch = backtest(weights, window, risk_free=rf)
hold = backtest(pd.DataFrame({"INDEX": [1.0]}, index=[weights.index[0]]), window, risk_free=rf)

FINDINGS = {
    "ret_bull": by_label["bull"], "ret_calm": by_label["calm"], "ret_bear": by_label["bear"],
    "ret_high_vol": by_label["high_volatility"],
    "ret_after_flag": 252 * next_day[flags == 1].mean(), "ret_after_no_flag": 252 * next_day[flags == 0].mean(),
    "switch_annual": switch["annual_return"], "switch_sharpe": switch["sharpe"], "switch_max_drawdown": switch["max_drawdown"],
    "hold_annual": hold["annual_return"], "hold_sharpe": hold["sharpe"], "hold_max_drawdown": hold["max_drawdown"],
    "flag_protects": bool(next_day[flags == 1].mean() < next_day[flags == 0].mean()),
    "explanation": "By the hindsight labels the index made its money in bull and calm markets and lost heavily in the "
                   "bear spells, but the flag the firm could have raised did not pick out worse days: switching to cash "
                   "halved the drawdown by holding less, not by knowing more.",
}
for key, value in FINDINGS.items():
    print(f"{key}: {value:.4f}" if isinstance(value, float) else f"{key}: {value}")
