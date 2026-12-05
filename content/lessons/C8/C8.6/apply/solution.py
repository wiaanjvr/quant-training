import numpy as np
import pandas as pd

from engine import backtest


def founder_targets(panel):
    """Top quintile of the founder score on each date, equal weights, in long format."""
    d = panel.loc[panel["score"].notna(), ["date", "company_id", "score"]].sort_values(["date", "company_id"], kind="stable")
    quintile = d.groupby("date")["score"].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False) + 1)
    top = d[quintile == 5]
    weight = 1.0 / top.groupby("date")["company_id"].transform("count")
    return pd.DataFrame({"date": top["date"], "company_id": top["company_id"], "weight": weight}).reset_index(drop=True)


def benchmark_targets(panel):
    """Every company in the universe on each date, equal weights, in long format."""
    d = panel[["date", "company_id"]].sort_values(["date", "company_id"], kind="stable")
    weight = 1.0 / d.groupby("date")["company_id"].transform("count")
    return d.assign(weight=weight).reset_index(drop=True)


def wide(targets):
    return targets.pivot(index="date", columns="company_id", values="weight").fillna(0.0)


panel = pd.read_parquet("signal_panel.parquet")
returns = panel.pivot(index="return_date", columns="company_id", values="next_return").sort_index()
rf = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")["RF"]
signals = panel.drop(columns=["next_return", "return_date"])

founder = backtest(wide(founder_targets(signals)), returns, risk_free=rf, periods_per_year=12)
bench = backtest(wide(benchmark_targets(signals)), returns, risk_free=rf, periods_per_year=12)
active = founder["net"] - bench["net"]
active_t = active.mean() / (active.std(ddof=1) / np.sqrt(len(active)))

FINDINGS = {
    "annual_return": founder["annual_return"], "volatility": founder["volatility"], "sharpe": founder["sharpe"],
    "max_drawdown": founder["max_drawdown"], "average_turnover": founder["average_turnover"],
    "benchmark_annual_return": bench["annual_return"], "benchmark_sharpe": bench["sharpe"],
    "active_return": 12 * active.mean(), "active_t": active_t,
    "evidence_of_edge": bool(abs(active_t) > 1.96),
    "explanation": "Gross of costs, the founder portfolio earned about what the equal-weighted universe earned: the active "
                   "return is a fraction of its standard error, so these 65 months show no edge, and they cannot show "
                   "what the next 65 will do.",
}
for key, value in FINDINGS.items():
    print(f"{key}: {value:.4f}" if isinstance(value, float) else f"{key}: {value}")
