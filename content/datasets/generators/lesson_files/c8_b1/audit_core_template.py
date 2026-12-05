"""Reviewed implementations from Parts 1 and 2 for C8.B1 Part 3."""
import math

import numpy as np
import pandas as pd

from costs import portfolio_costs
from engine import backtest


def _state(facts, panel_date, date_column):
    known = facts.loc[facts[date_column] <= panel_date]
    return (
        known.sort_values(["effective_on", "published_on"])
        .drop_duplicates("company_id", keep="last")
        .set_index("company_id")["founder_stake"]
    )


def point_in_time_score(panel, facts):
    rows = []
    for date, block in panel.sort_values(["date", "company_id"]).groupby("date"):
        state = _state(facts, date, "published_on")
        joined = block.merge(
            state.rename("founder_stake").reset_index(), on="company_id", how="left"
        )
        family = joined.loc[joined["founder_stake"].fillna(0.0) > 0].copy()
        low, high = family["founder_stake"].quantile([0.01, 0.99])
        family["raw"] = family["founder_stake"].clip(low, high)
        by = family.groupby("sector")["raw"]
        family["score"] = ((family["raw"] - by.transform("mean")) / by.transform("std")).where(
            by.transform("size") >= 5
        )
        rows.append(family[["date", "company_id", "score"]])
    return pd.concat(rows, ignore_index=True).sort_values(["date", "company_id"]).reset_index(drop=True)


def audit_evidence(panel, facts, vendor_universe):
    vendor_ids = set(vendor_universe["company_id"].astype(int))
    published, effective = [], []
    for date in sorted(panel["date"].unique()):
        block = panel.loc[panel["date"] == date]
        published.append(
            pd.Series(
                _state(facts, date, "published_on").reindex(block["company_id"]).to_numpy(),
                index=block.index,
            )
        )
        effective.append(
            pd.Series(
                _state(facts, date, "effective_on").reindex(block["company_id"]).to_numpy(),
                index=block.index,
            )
        )
    point_in_time = pd.concat(published).sort_index()
    as_effective = pd.concat(effective).sort_index()
    marked = panel.groupby("company_id")["survivor"].last().reindex(vendor_ids)
    return {
        "active_company_months": int(len(panel)),
        "missing_delisted_company_months": int((~panel["company_id"].isin(vendor_ids)).sum()),
        "premature_fact_company_months": int(
            point_in_time.fillna(0.0).ne(as_effective.fillna(0.0)).sum()
        ),
        "score_rows": int(len(point_in_time_score(panel, facts))),
        "universe_survivors_only": bool(
            len(marked) > 0 and marked.notna().all() and marked.all()
        ),
    }


def target_weights(panel, scores):
    active = panel[["date", "company_id"]].drop_duplicates()
    scored = scores.merge(active, on=["date", "company_id"], how="inner").dropna(subset=["score"])
    scored = scored.sort_values(["date", "company_id"])
    chosen = scored.loc[
        scored.groupby("date")["score"].transform(
            lambda values: pd.qcut(values.rank(method="first"), 5, labels=False) + 1
        ) == 5
    ].copy()
    chosen = chosen[["date", "company_id"]]
    chosen["weight"] = 1 / chosen.groupby("date")["company_id"].transform("count")
    return chosen.reset_index(drop=True)


def _wide(targets, columns):
    return targets.pivot(index="date", columns="company_id", values="weight").reindex(
        columns=columns
    ).fillna(0.0)


def _one(weights, returns, decision_map, liquidity, risk_free, aum):
    run = backtest(weights, returns, risk_free=risk_free, periods_per_year=12)
    trades = run["trades"].stack().rename("trade").rename_axis(
        ["return_date", "company_id"]
    ).reset_index()
    trades = trades.loc[trades["trade"] != 0].copy()
    reverse = {return_date: date for date, return_date in decision_map.items()}
    trades["date"] = trades["return_date"].map(reverse)
    by_decision = portfolio_costs(
        trades[["date", "company_id", "trade"]], liquidity, aum
    )
    by_return = by_decision.rename(index=decision_map)
    return run, run["gross"].sub(by_return, fill_value=0.0)


def costed_backtest(panel, scores, liquidity, risk_free, aum_usd_m=25.0):
    if not np.isfinite(aum_usd_m) or aum_usd_m <= 0:
        raise ValueError("AUM must be positive.")
    decisions = panel[["date", "return_date"]].drop_duplicates().sort_values("date")
    decision_map = dict(zip(decisions["date"], decisions["return_date"]))
    returns = panel.pivot(index="return_date", columns="company_id", values="next_return").sort_index()
    strategy = _wide(target_weights(panel, scores), returns.columns)
    benchmark_long = panel[["date", "company_id"]].sort_values(["date", "company_id"]).copy()
    benchmark_long["weight"] = 1 / benchmark_long.groupby("date")["company_id"].transform("count")
    benchmark = _wide(benchmark_long, returns.columns)
    risk_free = pd.Series(risk_free).reindex(returns.index).fillna(0.0)
    strategy_run, net = _one(strategy, returns, decision_map, liquidity, risk_free, aum_usd_m)
    benchmark_run, benchmark_net = _one(
        benchmark, returns, decision_map, liquidity, risk_free, aum_usd_m
    )
    wealth, gross_wealth = (1 + net).cumprod(), (1 + strategy_run["gross"]).cumprod()
    excess, gross_excess = net - risk_free, strategy_run["gross"] - risk_free
    return {
        "gross": strategy_run["gross"],
        "net": net,
        "benchmark_gross": benchmark_run["gross"],
        "benchmark_net": benchmark_net,
        "turnover": strategy_run["turnover"],
        "annual_return": float(wealth.iloc[-1] ** (12 / len(net)) - 1),
        "volatility": float(net.std(ddof=1) * math.sqrt(12)),
        "sharpe": float(excess.mean() / excess.std(ddof=1) * math.sqrt(12)),
        "max_drawdown": float((wealth / wealth.cummax() - 1).min()),
        "average_turnover": float(strategy_run["turnover"].mean()),
        "gross_active": float(12 * (strategy_run["gross"] - benchmark_run["gross"]).mean()),
        "net_active": float(12 * (net - benchmark_net).mean()),
        "annual_cost": float(12 * strategy_run["gross"].sub(net).mean()),
        "cost_drag": float(
            gross_wealth.iloc[-1] ** (12 / len(net))
            - wealth.iloc[-1] ** (12 / len(net))
        ),
        "gross_sharpe": float(
            gross_excess.mean() / gross_excess.std(ddof=1) * math.sqrt(12)
        ),
    }
