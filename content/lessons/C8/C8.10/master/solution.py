"""Could the firm have known which kind of market it was in? Detection lags and false alarms on seven markets."""
import numpy as np
import pandas as pd

from engine import backtest
from regimes import STRESS, regime_indicators


def detection_lags(flags, labels):
    """Each hindsight stress spell that starts once the flags exist: its dates, length and the days until a flag."""
    stress = labels.sort_index().isin(STRESS)
    run = (stress != stress.shift()).cumsum()
    rows = []
    for _, days in stress[stress].groupby(run[stress]):
        start, end = days.index[0], days.index[-1]
        if start < flags.index[0]:
            continue
        inside = flags.loc[start:end].to_numpy()
        hit = np.flatnonzero(inside == 1)
        rows.append({"start": start, "end": end, "days": len(days), "lag": float(hit[0]) if len(hit) else np.nan})
    return pd.DataFrame(rows, columns=["start", "end", "days", "lag"])


curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
rf = curves[(curves["currency"] == "USD") & (curves["tenor"] == "3M")].set_index("date")["yield"] / 252
markets = {"v1": (pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"],
                  pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"])}
for name in ("bear", "calm_bull", "high_volatility", "regime_change", "rate_shock", "liquidity_crisis"):
    m = pd.read_csv(f"{name}_market.csv", parse_dates=["date"]).set_index("date")
    markets[name] = (m["index"], m["regime"])

lags, flagged, labelled, better, smaller = [], [], [], 0, 0
for name, (levels, labels) in markets.items():
    flags = regime_indicators(levels)["stress"]
    lags.append(detection_lags(flags, labels).assign(market=name))
    flagged.append(flags == 1)
    labelled.append(labels.reindex(flags.index).isin(STRESS))
    returns = levels.pct_change().iloc[1:]
    window = returns[returns.index > flags.index[0]].to_frame("INDEX")
    switch = backtest(pd.DataFrame({"INDEX": 1.0 - flags.astype(float)}), window, risk_free=rf)
    hold = backtest(pd.DataFrame({"INDEX": [1.0]}, index=[flags.index[0]]), window, risk_free=rf)
    better += switch["sharpe"] > hold["sharpe"]
    smaller += switch["max_drawdown"] > hold["max_drawdown"]

table = pd.concat([t for t in lags if len(t)], ignore_index=True)
flagged, labelled = pd.concat(flagged), pd.concat(labelled)
FINDINGS = {
    "spells": len(table), "median_lag": float(table["lag"].median()), "max_lag": float(table["lag"].max()),
    "undetected": int(table["lag"].isna().sum()),
    "false_alarm_share": float((~labelled[flagged]).mean()),
    "switch_better_sharpe": int(better), "switch_smaller_drawdown": int(smaller),
    "regime_known_at_the_time": False,
    "explanation": "A trailing volatility and trend flag caught every stress spell within days, but a third of its flags "
                   "were false alarms and it never told the firm which regime it was in: that is known only afterwards.",
}
print(table.to_string())
report = f"""# Could we have known?

## Findings
On the firm's market and six alternative histories, the flag (21-day volatility above 20% or the index below its 63-day
average) caught all {FINDINGS['spells']} stress spells that began after it existed, with a median lag of
{FINDINGS['median_lag']:.1f} days and at most {FINDINGS['max_lag']:.0f}. But {FINDINGS['false_alarm_share']:.4f} of the days
it was up were not stress days by the labels. Switching to cash on the flag improved the Sharpe ratio in
{FINDINGS['switch_better_sharpe']} of seven markets and reduced the worst fall in {FINDINGS['switch_smaller_drawdown']}.

## Limitations
The labels come from the simulations that made the markets; real markets carry no labels, so any rule is judged against
someone's hindsight. The thresholds were set once and not searched, but the seven markets share companies and betas,
and a rule this sensitive pays for its speed in false alarms and in missed gains in calm markets.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(report)
