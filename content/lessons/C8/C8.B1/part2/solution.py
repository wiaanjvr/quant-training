import math

import numpy as np
import pandas as pd

from costs import portfolio_costs
from engine import backtest


def _state(facts, panel_date, date_column):
    known = facts.loc[facts[date_column] <= panel_date]
    return (
        known.sort_values(["effective_on", "published_on"], kind="stable")
        .drop_duplicates("company_id", keep="last")
        .set_index("company_id")["founder_stake"]
    )


def point_in_time_score(panel, facts):
    rows = []
    ordered = panel.sort_values(["date", "company_id"], kind="stable")
    for date, block in ordered.groupby("date", sort=True):
        state = _state(facts, date, "published_on")
        joined = block.merge(
            state.rename("founder_stake").reset_index(), on="company_id", how="left"
        )
        family = joined.loc[joined["founder_stake"].fillna(0.0) > 0].copy()
        if not len(family):
            continue
        low, high = family["founder_stake"].quantile([0.01, 0.99])
        family["raw"] = family["founder_stake"].clip(low, high)
        by = family.groupby("sector")["raw"]
        family["score"] = ((family["raw"] - by.transform("mean")) / by.transform("std")).where(
            by.transform("size") >= 5
        )
        rows.append(family[["date", "company_id", "score"]])
    return pd.concat(rows, ignore_index=True).sort_values(
        ["date", "company_id"], kind="stable"
    ).reset_index(drop=True)


def target_weights(panel, scores):
    active = panel[["date", "company_id"]].drop_duplicates()
    scored = scores.merge(active, on=["date", "company_id"], how="inner").dropna(subset=["score"])
    scored = scored.sort_values(["date", "company_id"], kind="stable")
    quintile = scored.groupby("date")["score"].transform(
        lambda values: pd.qcut(values.rank(method="first"), 5, labels=False) + 1
    )
    chosen = scored.loc[quintile == 5, ["date", "company_id"]].copy()
    chosen["weight"] = 1 / chosen.groupby("date")["company_id"].transform("count")
    return chosen.sort_values(["date", "company_id"]).reset_index(drop=True)


def _wide_targets(targets, assets):
    return targets.pivot(index="date", columns="company_id", values="weight").reindex(columns=assets).fillna(0.0)


def _costed_one(weights, returns, decision_map, liquidity, risk_free, aum):
    run = backtest(weights, returns, risk_free=risk_free, periods_per_year=12)
    trade_rows = (
        run["trades"]
        .stack()
        .rename("trade")
        .rename_axis(["return_date", "company_id"])
        .reset_index()
    )
    trade_rows = trade_rows.loc[trade_rows["trade"] != 0].copy()
    return_to_decision = {return_date: date for date, return_date in decision_map.items()}
    trade_rows["date"] = trade_rows["return_date"].map(return_to_decision)
    cost_by_decision = portfolio_costs(
        trade_rows[["date", "company_id", "trade"]], liquidity, aum
    )
    cost_at_return = cost_by_decision.rename(index={date: return_date for date, return_date in decision_map.items()})
    net = run["gross"].sub(cost_at_return, fill_value=0.0)
    return run, net, trade_rows


def costed_backtest(panel, scores, liquidity, risk_free, aum_usd_m=25.0):
    if not np.isfinite(aum_usd_m) or aum_usd_m <= 0:
        raise ValueError("AUM must be positive.")
    decisions = panel[["date", "return_date"]].drop_duplicates().sort_values("date")
    decision_map = dict(zip(decisions["date"], decisions["return_date"]))
    returns = panel.pivot(index="return_date", columns="company_id", values="next_return").sort_index()
    assets = returns.columns
    strategy_long = target_weights(panel, scores)
    strategy = _wide_targets(strategy_long, assets)
    benchmark_long = panel[["date", "company_id"]].sort_values(["date", "company_id"]).copy()
    benchmark_long["weight"] = 1 / benchmark_long.groupby("date")["company_id"].transform("count")
    benchmark = _wide_targets(benchmark_long, assets)
    risk_free = pd.Series(risk_free).reindex(returns.index).fillna(0.0)
    strategy_run, strategy_net, _ = _costed_one(
        strategy, returns, decision_map, liquidity, risk_free, aum_usd_m
    )
    benchmark_run, benchmark_net, _ = _costed_one(
        benchmark, returns, decision_map, liquidity, risk_free, aum_usd_m
    )
    growth = (1.0 + strategy_net).cumprod()
    excess = strategy_net - risk_free
    net_annual = growth.iloc[-1] ** (12 / len(strategy_net)) - 1
    gross_growth = (1.0 + strategy_run["gross"]).cumprod()
    gross_annual = gross_growth.iloc[-1] ** (12 / len(strategy_run["gross"])) - 1
    gross_excess = strategy_run["gross"] - risk_free
    return {
        "gross": strategy_run["gross"],
        "net": strategy_net,
        "benchmark_gross": benchmark_run["gross"],
        "benchmark_net": benchmark_net,
        "turnover": strategy_run["turnover"],
        "annual_return": float(net_annual),
        "volatility": float(strategy_net.std(ddof=1) * math.sqrt(12)),
        "sharpe": float(excess.mean() / excess.std(ddof=1) * math.sqrt(12)),
        "max_drawdown": float((growth / growth.cummax() - 1).min()),
        "average_turnover": float(strategy_run["turnover"].mean()),
        "gross_active": float(12 * (strategy_run["gross"] - benchmark_run["gross"]).mean()),
        "net_active": float(12 * (strategy_net - benchmark_net).mean()),
        "annual_cost": float(12 * strategy_run["gross"].sub(strategy_net).mean()),
        "cost_drag": float(gross_annual - net_annual),
        "gross_sharpe": float(
            gross_excess.mean() / gross_excess.std(ddof=1) * math.sqrt(12)
        ),
    }


panel = pd.read_csv("audit_panel.csv", parse_dates=["date", "return_date"])
facts = pd.read_csv("founder_facts.csv", parse_dates=["effective_on", "published_on"])
liquidity = pd.read_csv("liquidity.csv", parse_dates=["date"])
risk_free = pd.read_csv("risk_free.csv", parse_dates=["return_date"]).set_index("return_date")["rf"]
scores = point_in_time_score(panel, facts)
audit = costed_backtest(panel, scores, liquidity, risk_free, 25.0)
FINDINGS = {
    "net_sharpe": audit["sharpe"],
    "gross_sharpe": audit["gross_sharpe"],
    "net_active": audit["net_active"],
    "gross_active": audit["gross_active"],
    "annual_cost": audit["annual_cost"],
    "cost_drag": audit["cost_drag"],
    "max_drawdown": audit["max_drawdown"],
    "vendor_claim_survives": abs(audit["sharpe"] - 3.0606240874676036) <= 0.10,
    "explanation": (
        "The honest implementation keeps only published founder states and a live universe, waits for the first "
        "post-decision return and prices each trade at its company and date. The resulting net Sharpe is far from "
        "the selected vendor headline, while the remaining active return and cost figures are still estimates on "
        "one simulated history rather than evidence of future profit."
    ),
}
print(FINDINGS)

