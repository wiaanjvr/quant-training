"""Independently derive C8.B1 figures from its frozen support files."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats


ROOT = Path(__file__).resolve().parents[5]
FILES = ROOT / "content/lessons/C8/C8.B1/part3/files"
PANEL = pd.read_csv(FILES / "audit_panel.csv", parse_dates=["date", "return_date"])
FACTS = pd.read_csv(FILES / "founder_facts.csv", parse_dates=["effective_on", "published_on"])
LIQUIDITY = pd.read_csv(FILES / "liquidity.csv", parse_dates=["date"])
RF = pd.read_csv(FILES / "risk_free.csv", parse_dates=["return_date"]).set_index("return_date")["rf"]
VARIATIONS = pd.read_csv(FILES / "vendor_variations.csv", parse_dates=["return_date"]).set_index("return_date")
EULER = 0.5772156649015329


def pit_score(panel: pd.DataFrame, facts: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, block in panel.sort_values(["date", "company_id"]).groupby("date"):
        known = facts.loc[facts["published_on"] <= block["date"].iloc[0]]
        state = (
            known.sort_values(["effective_on", "published_on"])
            .drop_duplicates("company_id", keep="last")
        )
        joined = block.merge(state[["company_id", "founder_stake"]], on="company_id", how="left")
        joined = joined.loc[joined["founder_stake"].fillna(0.0) > 0].copy()
        low, high = joined["founder_stake"].quantile([0.01, 0.99])
        joined["raw"] = joined["founder_stake"].clip(low, high)
        counts = joined.groupby("sector")["raw"].transform("size")
        mean = joined.groupby("sector")["raw"].transform("mean")
        sd = joined.groupby("sector")["raw"].transform("std")
        joined["score"] = np.where(counts >= 5, (joined["raw"] - mean) / sd, np.nan)
        rows.append(joined[["date", "company_id", "score"]])
    return pd.concat(rows).sort_values(["date", "company_id"]).reset_index(drop=True)


def annual_sharpe(values: pd.Series, excess: bool = True) -> float:
    aligned = values
    if excess:
        aligned = values - RF.reindex(values.index).fillna(0.0)
    return float(aligned.mean() / aligned.std(ddof=1) * math.sqrt(12))


def walk(values: np.ndarray, train: int = 24, test: int = 6) -> float:
    earned = []
    for start in range(0, len(values) - train - test + 1, test):
        block = values[start:start + train]
        score = block.mean(axis=0) / block.std(axis=0, ddof=1)
        eligible = np.flatnonzero(np.isfinite(score) & (block.std(axis=0, ddof=1) > 1e-14))
        choice = int(eligible[np.argmax(score[eligible])])
        earned.extend(values[start + train:start + train + test, choice])
    earned = np.asarray(earned)
    return float(earned.mean() / earned.std(ddof=1) * math.sqrt(12))


def event_run(targets: pd.DataFrame, returns: pd.DataFrame):
    dates = returns.index
    positions = []
    trades = np.zeros_like(returns.to_numpy(float))
    held = []
    effective_rows = dates.searchsorted(targets.index, side="right")
    decisions = {
        int(row): values
        for row, values in zip(effective_rows, targets.to_numpy(float))
        if row < len(dates)
    }
    weights = np.zeros(len(returns.columns))
    for row, asset_returns in enumerate(returns.fillna(0.0).to_numpy(float)):
        if row in decisions:
            trades[row] = decisions[row] - weights
            weights = decisions[row].copy()
        held.append(weights.copy())
        gross = weights @ asset_returns + (1 - weights.sum()) * RF.loc[dates[row]]
        positions.append(gross)
        weights = weights * (1 + asset_returns) / (1 + gross) if 1 + gross > 0 else weights * 0
    return (
        pd.Series(positions, index=dates),
        pd.DataFrame(trades, index=dates, columns=returns.columns),
    )


def audited_costs() -> dict[str, float]:
    eligible = SCORES.dropna(subset=["score"]).sort_values(["date", "company_id"])
    top = eligible.loc[
        eligible.groupby("date")["score"].transform(
            lambda x: pd.qcut(x.rank(method="first"), 5, labels=False) + 1
        ) == 5
    ].copy()
    top["weight"] = 1 / top.groupby("date")["company_id"].transform("size")
    returns = PANEL.pivot(index="return_date", columns="company_id", values="next_return").sort_index()
    targets = top.pivot(index="date", columns="company_id", values="weight").reindex(
        columns=returns.columns
    ).fillna(0.0)
    bench_long = PANEL[["date", "company_id"]].copy()
    bench_long["weight"] = 1 / bench_long.groupby("date")["company_id"].transform("size")
    benchmark = bench_long.pivot(index="date", columns="company_id", values="weight").reindex(
        columns=returns.columns
    ).fillna(0.0)
    formation = PANEL[["date", "return_date"]].drop_duplicates()
    return_to_date = dict(zip(formation["return_date"], formation["date"]))
    date_to_return = dict(zip(formation["date"], formation["return_date"]))

    def run(weights):
        gross, trades = event_run(weights, returns)
        rows = trades.stack().rename("trade").rename_axis(["return_date", "company_id"]).reset_index()
        rows = rows.loc[rows["trade"] != 0].assign(
            date=lambda frame: frame["return_date"].map(return_to_date)
        )
        rows = rows.merge(LIQUIDITY, on=["date", "company_id"], how="inner")
        value = rows["trade"].abs() * 25.0
        bps = (
            3
            + rows["spread_bps"] / 2
            + 1e4
            * 0.5
            * rows["daily_vol"]
            * np.sqrt(value / rows["adv_usd_m"])
        )
        costs = (rows["trade"].abs() * bps / 1e4).groupby(rows["date"]).sum()
        costs = costs.rename(index=date_to_return)
        return gross, gross.sub(costs, fill_value=0.0)

    gross, net = run(targets)
    benchmark_gross, benchmark_net = run(benchmark)
    excess = net - RF.reindex(net.index)
    gross_wealth = (1 + gross).cumprod()
    wealth = (1 + net).cumprod()
    return {
        "net_sharpe": float(excess.mean() / excess.std(ddof=1) * math.sqrt(12)),
        "gross_active": float(12 * (gross - benchmark_gross).mean()),
        "net_active": float(12 * (net - benchmark_net).mean()),
        "annual_cost": float(12 * gross.sub(net).mean()),
        "cost_drag": float(
            gross_wealth.iloc[-1] ** (12 / len(net))
            - wealth.iloc[-1] ** (12 / len(net))
        ),
        "max_drawdown": float((wealth / wealth.cummax() - 1).min()),
    }


SCORES = pit_score(PANEL, FACTS)
VENDOR_UNIVERSE = pd.read_csv(FILES / "vendor_universe.csv")
premature = PANEL["pit_stake"].fillna(0.0).ne(PANEL["effective_stake"].fillna(0.0)).sum()
missing = PANEL.loc[~PANEL["survivor"]].shape[0]
first = VARIATIONS.iloc[:24].mean() / VARIATIONS.iloc[:24].std(ddof=1) * math.sqrt(12)
full = VARIATIONS.mean() / VARIATIONS.std(ddof=1) * math.sqrt(12)
winner = full.idxmax()
observed = walk(VARIATIONS.to_numpy(float))
rng = np.random.default_rng(20261220)
permuted = np.asarray(
    [walk(VARIATIONS.to_numpy(float)[rng.permutation(len(VARIATIONS))]) for _ in range(4000)]
)
monthly = VARIATIONS.mean() / VARIATIONS.std(ddof=1)
threshold = monthly.std(ddof=1) * (
    (1 - EULER) * stats.norm.ppf(1 - 1 / len(monthly))
    + EULER * stats.norm.ppf(1 - 1 / (len(monthly) * math.e))
)
selected = VARIATIONS[winner].to_numpy(float)
sr = selected.mean() / selected.std(ddof=1)
skew = stats.skew(selected)
kurtosis = stats.kurtosis(selected, fisher=False)
dsr = stats.norm.cdf(
    (sr - threshold)
    * math.sqrt(len(selected) - 1)
    / math.sqrt(1 - skew * sr + (kurtosis - 1) / 4 * sr**2)
)
development = VARIATIONS.iloc[:53].mean() / VARIATIONS.iloc[:53].std(ddof=1)
holdout = VARIATIONS[development.idxmax()].iloc[53:]
COSTED = audited_costs()

print(f"point_in_time_scores={len(SCORES)}")
print(f"missing_delisted_company_months={missing}")
print(f"premature_fact_company_months={premature}")
print(f"vendor_sharpe={first.max():.8f} winner={first.idxmax()}")
print(f"full_sample_sharpe={full.max():.8f} winner={winner}")
print(f"walk_forward_sharpe={observed:.8f}")
print(f"permutation_p={(1 + np.count_nonzero(permuted >= observed)) / (1 + len(permuted)):.8f}")
print(f"deflated_probability={dsr:.8f}")
print(f"holdout_sharpe={holdout.mean() / holdout.std(ddof=1) * math.sqrt(12):.8f}")
for name, value in COSTED.items():
    print(f"{name}={value:.12f}")
assert math.isclose(COSTED["net_sharpe"], 0.17122517027316062, rel_tol=1e-10)
assert math.isclose(COSTED["gross_active"], 0.01623796072984457, rel_tol=1e-10)
assert math.isclose(COSTED["net_active"], 0.011533144656517598, rel_tol=1e-10)
assert math.isclose(COSTED["annual_cost"], 0.006540443674735228, rel_tol=1e-10)
assert math.isclose(COSTED["cost_drag"], 0.006917710248937725, rel_tol=1e-10)
print(json.dumps(json.loads((FILES / "vendor_claim.json").read_text()), indent=2))
