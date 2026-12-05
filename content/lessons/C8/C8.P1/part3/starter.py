import numpy as np
import pandas as pd

from engine import backtest


def factor_targets(panel):
    data = panel.loc[panel["score"].notna(), ["date", "company_id", "score"]].sort_values(
        ["date", "company_id"]
    ).copy()
    data["quintile"] = data.groupby("date")["score"].transform(
        lambda score: pd.qcut(score.rank(method="first"), 5, labels=False) + 1
    )
    selected = data.loc[data["quintile"] == 5].copy()
    selected["weight"] = 1 / selected.groupby("date")["company_id"].transform("count")
    return selected[["date", "company_id", "weight"]].reset_index(drop=True)


def benchmark_targets(panel):
    data = panel[["date", "company_id"]].sort_values(["date", "company_id"]).copy()
    data["weight"] = 1 / data.groupby("date")["company_id"].transform("count")
    return data.reset_index(drop=True)


def costed_model(panel, factors, cost_bps=25.0):
    if not np.isfinite(cost_bps) or cost_bps < 0:
        raise ValueError("Trading costs cannot be negative.")
    returns = panel.pivot(
        index="return_date", columns="company_id", values="next_return"
    ).sort_index()
    risk_free = factors["RF"].reindex(returns.index)
    factor = factor_targets(panel).pivot(
        index="date", columns="company_id", values="weight"
    ).fillna(0.0)
    benchmark = benchmark_targets(panel).pivot(
        index="date", columns="company_id", values="weight"
    ).fillna(0.0)
    portfolio_result = backtest(
        factor, returns, cost_bps=cost_bps, risk_free=risk_free, periods_per_year=12
    )
    benchmark_result = backtest(
        benchmark,
        returns,
        cost_bps=cost_bps,
        risk_free=risk_free,
        periods_per_year=12,
    )
    return {
        "portfolio": portfolio_result,
        "benchmark": benchmark_result,
        "active": portfolio_result["net"] - benchmark_result["net"],
    }


# Implement walk_forward_record, locked_holdout, adjust_p, FINDINGS and report.md.
