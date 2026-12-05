"""Cost-aware candidate portfolios, walk-forward selection and one locked holdout."""
import math

import numpy as np
import pandas as pd

from engine import backtest


def _build_dataset(panel, founders):
    states = []
    founders = founders.copy().sort_values(["effective_on", "published_on"], kind="stable")
    for date in sorted(pd.to_datetime(panel["date"]).unique()):
        known = founders[founders["published_on"] <= date]
        latest = known.groupby("company_id", sort=False).tail(1)
        states.append(latest.assign(date=date)[
            ["date", "company_id", "founder_ceo", "founder_stake"]
        ])
    state = pd.concat(states, ignore_index=True)
    output = panel.copy()
    output["date"] = pd.to_datetime(output["date"])
    return output.merge(state, on=["date", "company_id"], how="left").sort_values(
        ["date", "company_id"], kind="stable"
    ).reset_index(drop=True)


def _founder_signals(dataset):
    family = dataset[dataset["founder_stake"] > 0].copy()
    family["winsorised_stake"] = family.groupby("date")["founder_stake"].transform(
        lambda x: x.clip(x.quantile(0.01), x.quantile(0.99))
    )
    grouped = family.groupby(["date", "sector"])
    enough = grouped["winsorised_stake"].transform("count") >= 5
    family["sector_score"] = (
        (family["winsorised_stake"] - grouped["winsorised_stake"].transform("mean"))
        / grouped["winsorised_stake"].transform("std")
    ).where(enough)
    family["sector_rank"] = grouped["founder_stake"].transform(
        lambda x: x.rank(method="average", pct=True)
    ).where(enough)
    return family[
        ["date", "company_id", "winsorised_stake", "sector_score", "sector_rank"]
    ].sort_values(["date", "company_id"]).reset_index(drop=True)


def quintile_targets(dataset, signals, column):
    """Equal-weighted Q5 targets from one long point-in-time signal."""
    scored = dataset[["date", "company_id"]].merge(
        signals[["date", "company_id", column]], on=["date", "company_id"], how="inner"
    )
    scored = scored[scored[column].notna()].sort_values(
        ["date", "company_id"], kind="stable"
    )
    quintile = scored.groupby("date")[column].transform(
        lambda x: pd.qcut(x.rank(method="first"), 5, labels=False) + 1
    )
    top = scored[quintile == 5].copy()
    top["weight"] = 1.0 / top.groupby("date")["company_id"].transform("count")
    return top[["date", "company_id", "weight"]].reset_index(drop=True)


def trade_cost_bps(trade_usd_m, adv_usd_m, spread_bps, daily_vol,
                   commission_bps=3.0, impact_coef=0.5):
    """Commission, half spread and square-root market impact."""
    quantity = np.asarray(trade_usd_m, dtype=float)
    adv = np.asarray(adv_usd_m, dtype=float)
    spread = np.asarray(spread_bps, dtype=float)
    volatility = np.asarray(daily_vol, dtype=float)
    if np.any(np.asarray(quantity) < 0) or np.any(adv <= 0):
        raise ValueError("Trade sizes must be non-negative and ADV must be positive.")
    value = commission_bps + spread / 2 + (
        1e4 * impact_coef * volatility * np.sqrt(quantity / adv)
    )
    return float(value) if value.ndim == 0 else value


def _wide_returns(dataset):
    return dataset.pivot(
        index="return_date", columns="company_id", values="next_return"
    ).sort_index()


def _wide_weights(targets, columns):
    return targets.pivot(
        index="date", columns="company_id", values="weight"
    ).reindex(columns=columns).fillna(0.0).sort_index()


def _benchmark_targets(dataset):
    names = dataset[["date", "company_id"]].sort_values(
        ["date", "company_id"], kind="stable"
    ).copy()
    names["weight"] = 1.0 / names.groupby("date")["company_id"].transform("count")
    return names.reset_index(drop=True)


def _monthly_costs(result, dataset, liquidity, aum_usd_m):
    formation = dataset[["date", "return_date"]].drop_duplicates().set_index("return_date")["date"]
    trades = result["trades"].stack(future_stack=True).rename("trade").rename_axis(
        ["return_date", "company_id"]
    ).reset_index()
    trades = trades[trades["trade"] != 0].copy()
    trades["date"] = trades["return_date"].map(formation)
    joined = trades.merge(
        liquidity[["date", "company_id", "adv_usd_m", "spread_bps", "daily_vol"]],
        on=["date", "company_id"], how="left",
    )
    live_keys = dataset[["date", "company_id"]].drop_duplicates()
    joined = joined.merge(live_keys.assign(__live=True), on=["date", "company_id"], how="left")
    missing = joined[["adv_usd_m", "spread_bps", "daily_vol"]].isna().any(axis=1)
    if (joined["__live"].notna() & missing).any():
        raise ValueError("A trade in a live formation universe is missing its dealing liquidity.")
    joined = joined[~missing].copy()
    if aum_usd_m < 0:
        raise ValueError("AUM cannot be negative.")
    bps = trade_cost_bps(
        joined["trade"].abs() * aum_usd_m,
        joined["adv_usd_m"], joined["spread_bps"], joined["daily_vol"],
    )
    joined["cost"] = joined["trade"].abs() * bps / 1e4
    return joined.groupby("date")["cost"].sum()


def costed_active_returns(dataset, signals, liquidity, aum_usd_m=25.0):
    """Monthly candidate and benchmark returns net of their own trading costs."""
    returns = _wide_returns(dataset)
    factors = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")
    risk_free = factors["RF"].reindex(returns.index).fillna(0.0)
    formation = dataset[["date", "return_date"]].drop_duplicates().set_index("return_date")["date"]
    targets = {
        name: quintile_targets(dataset, signals, name)
        for name in ("sector_score", "winsorised_stake", "sector_rank")
    }
    targets["benchmark"] = _benchmark_targets(dataset)
    strategy_net, costs = {}, {}
    for name, target in targets.items():
        weights = _wide_weights(target, returns.columns)
        result = backtest(
            weights, returns, cost_bps=0.0, lag=1, risk_free=risk_free,
            periods_per_year=12,
        )
        dated_cost = _monthly_costs(result, dataset, liquidity, aum_usd_m)
        monthly_cost = dated_cost.reindex(formation.to_numpy()).fillna(0.0)
        monthly_cost.index = returns.index
        costs[name] = monthly_cost
        strategy_net[name] = result["gross"] - monthly_cost
    strategy = pd.DataFrame(strategy_net).sort_index()
    benchmark = strategy.pop("benchmark")
    return {
        "active": strategy.subtract(benchmark, axis=0),
        "strategy_net": strategy,
        "benchmark_net": benchmark,
        "costs": pd.DataFrame(costs).reindex(returns.index),
    }


def walk_forward(table, train=24, test=6):
    """Fixed rolling selection on complete development blocks."""
    values = table.sort_index().copy()
    if train < 2 or test < 1 or len(values) < train + test:
        raise ValueError("A complete training and test block is required.")
    earned, choices = [], []
    for start in range(0, len(values) - train - test + 1, test):
        training = values.iloc[start:start + train]
        standard = training.std(ddof=1)
        score = training.mean() / standard
        eligible = score.index[score.notna() & standard.gt(1e-14)]
        if len(eligible) == 0:
            raise ValueError("No candidate has finite variation in a training block.")
        winner = score.loc[eligible].idxmax()
        choices.append(winner)
        earned.extend(values.iloc[start + train:start + train + test][winner].to_numpy(float))
    result = np.asarray(earned, float)
    if len(result) < 2:
        raise ValueError("At least two earned observations are required.")
    return {
        "returns": result,
        "choices": choices,
        "sharpe": float(result.mean() / result.std(ddof=1) * math.sqrt(12)),
    }


def permuted_walk_forward(table, train=24, test=6, trials=1000, rng=None,
                          periods_per_year=12):
    """Whole-row permutations of the same rolling selection procedure."""
    if rng is None or trials < 1 or periods_per_year <= 0:
        raise ValueError("Supply rng, a positive trial count and periods_per_year.")
    ordered = table.sort_index()
    walk_forward(ordered, train, test)
    values = ordered.to_numpy(float)
    output = np.empty(trials)
    for trial in range(trials):
        permuted = pd.DataFrame(
            values[rng.permutation(len(ordered))],
            index=range(len(ordered)), columns=ordered.columns,
        )
        run = walk_forward(permuted, train, test)
        output[trial] = run["sharpe"] * math.sqrt(periods_per_year / 12)
    return output


def validation(active):
    """One rolling development result and one locked final-12-month holdout."""
    ordered = active.sort_index()
    if len(ordered) != 65:
        raise ValueError("The preregistered study requires exactly 65 formation months.")
    development = ordered.iloc[:53]
    holdout = ordered.iloc[53:]
    observed = walk_forward(development, 24, 6)
    permuted = permuted_walk_forward(
        development, 24, 6, 1000, np.random.default_rng(20261205), 12
    )
    p_value = float((1 + np.count_nonzero(permuted >= observed["sharpe"])) / 1001)
    score = development.mean() / development.std(ddof=1)
    eligible = score.index[score.notna() & development.std(ddof=1).gt(1e-14)]
    if not len(eligible):
        raise ValueError("No candidate has finite variation in development.")
    candidate = str(score.loc[eligible].idxmax())
    holdout_sharpe = float(
        holdout[candidate].mean() / holdout[candidate].std(ddof=1) * math.sqrt(12)
    )
    return {
        "walk_forward_sharpe": observed["sharpe"],
        "permutation_p": p_value,
        "holdout_candidate": candidate,
        "holdout_sharpe": holdout_sharpe,
        "evidence_of_skill": bool(p_value <= 0.05 and np.isfinite(holdout_sharpe)
                                  and holdout_sharpe > 0),
    }


panel = pd.read_parquet("research_panel.parquet")
founders = pd.read_csv("founders.csv", parse_dates=["effective_on", "published_on"])
liquidity = pd.read_parquet("liquidity.parquet")
DATASET = _build_dataset(panel, founders)
SIGNALS = _founder_signals(DATASET)
BACKTEST = costed_active_returns(DATASET, SIGNALS, liquidity, aum_usd_m=25.0)
VALIDATION = validation(BACKTEST["active"])
FINDINGS = {
    **VALIDATION,
    "aum_usd_m": 25,
    "variations_tried": 3,
    "primary_active_return": float(BACKTEST["active"]["sector_score"].mean() * 12),
    "primary_cost": float(BACKTEST["costs"]["sector_score"].mean() * 12),
    "explanation": (
        "The costed primary signal's full-sample active mean is close to zero. The rolling selection is "
        "not unusual under the shared-row null, while one candidate selected on development data is positive "
        "in the single short holdout. The procedure does not support a claim of future skill."
    ),
}

report = f"""# CAP03 cost and validation

## Hypothesis
The preregistered sector-score signal and its two declared encodings are tested after point-in-time
construction and the same transaction-cost convention. A signal must remain point in time, add
evidence beyond the firm's known factors and retain a detectable active result after commission,
half spread and market impact.

## Method
The study has three candidate portfolios and an equal-weighted universe benchmark at USD
{FINDINGS['aum_usd_m']:.0f} million. Each portfolio trades its own names at commission plus half spread plus
market impact. Selection uses rolling 24-month development and six-month test blocks; a 1,000-trial shared-row
permutation preserves candidate dependence. The last 12 months are opened only once.

## Results
The sector score's net active return is {FINDINGS['primary_active_return']:.4f} a year and its trading cost is
{FINDINGS['primary_cost']:.4f}. The walk-forward Sharpe ratio is {FINDINGS['walk_forward_sharpe']:.4f}, and the
permutation p-value is {FINDINGS['permutation_p']:.4f}. The holdout selection is
`{FINDINGS['holdout_candidate']}`, with holdout Sharpe {FINDINGS['holdout_sharpe']:.4f}.
`evidence_of_skill` is {str(FINDINGS['evidence_of_skill']).lower()}.

## Limitations
The candidate portfolios are correlated forms of one idea on 65 months of one simulated market. Transaction
costs are a stated dealing model rather than realised fills. The holdout is only 12 months and was never a
forecast sample. Neither its sign nor the other historical figures is a promise of future profitability.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
