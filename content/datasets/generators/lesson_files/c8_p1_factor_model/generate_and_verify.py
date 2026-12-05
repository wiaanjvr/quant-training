"""Derive C8.P1's reference keys without importing any player-facing solution.

Run with:
    cd backend && sandbox/.venv/bin/python ../content/datasets/generators/lesson_files/c8_p1_factor_model/generate_and_verify.py

The expected figures are written beside this file, in the generator's own scope.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats


ROOT = Path(__file__).resolve().parents[5]
CONTENT = ROOT / "content"
OUT = Path(__file__).resolve().with_name("expected_c8_p1.json")


def point_in_time_score(panel, founders):
    pieces = []
    for day, day_panel in panel.groupby("date", sort=True):
        known = founders[founders["published_on"] <= day].sort_values(
            ["effective_on", "published_on"]
        )
        state = known.drop_duplicates("company_id", keep="last")
        joined = day_panel[["date", "company_id", "sector"]].merge(
            state[["company_id", "founder_stake"]], on="company_id", how="left"
        )
        family = joined[joined["founder_stake"] > 0].copy()
        if family.empty:
            continue
        low, high = np.percentile(family["founder_stake"], [1, 99])
        family["x"] = family["founder_stake"].clip(low, high)
        family["score"] = (
            family.groupby("sector")["x"].transform(
                lambda x: (x - x.mean()) / x.std(ddof=1)
                if len(x) >= 5
                else np.nan
            )
        )
        pieces.append(
            family.loc[family["score"].notna(), ["date", "company_id", "score"]]
        )
    return pd.concat(pieces).sort_values(["date", "company_id"]).reset_index(drop=True)


def factor_from_score(panel):
    values = {}
    for _, day in panel.groupby("date", sort=True):
        score = day["score"].to_numpy(float)
        cap = day["mcap"].to_numpy(float)
        returns = day["next_return"].to_numpy(float)
        have = np.isfinite(score)
        low, high = np.percentile(score[have], [30, 70])
        small = cap <= np.median(cap[np.isfinite(cap)])

        def weighted(mask):
            good = mask & np.isfinite(cap) & np.isfinite(returns)
            return float(np.dot(cap[good], returns[good]) / cap[good].sum())

        values[day["return_date"].iloc[0]] = 0.5 * (
            weighted(have & small & (score >= high))
            + weighted(have & ~small & (score >= high))
            - weighted(have & small & (score <= low))
            - weighted(have & ~small & (score <= low))
        )
    return pd.Series(values, name="FOUNDER").sort_index()


def fama_macbeth(panel):
    output = {}
    for day, rows in panel.groupby("date", sort=True):
        data = pd.DataFrame(
            {
                "score": rows["score"].to_numpy(float),
                "size": np.log(rows["mcap"].to_numpy(float)),
                "value": np.log(rows["bm"].to_numpy(float)),
                "quality": rows["roe"].to_numpy(float),
                "return": rows["next_return"].to_numpy(float),
            }
        ).replace([np.inf, -np.inf], np.nan).dropna()
        if len(data) < 50:
            continue
        for name in ("size", "value", "quality"):
            low, high = np.percentile(data[name], [1, 99])
            clipped = data[name].clip(low, high)
            data[name] = (clipped - clipped.mean()) / clipped.std(ddof=1)
        x = np.column_stack(
            [np.ones(len(data)), data[["score", "size", "value", "quality"]]]
        )
        output[day] = float(
            np.linalg.lstsq(x, data["return"], rcond=None)[0][1]
        )
    return pd.Series(output).sort_index()


def newey_mean_t(values, lags=3):
    values = np.asarray(values, float)
    centred = values - values.mean()
    n = len(values)
    long_run = centred @ centred / n
    for lag in range(1, lags + 1):
        long_run += (
            2
            * (1 - lag / (lags + 1))
            * (centred[lag:] @ centred[: n - lag])
            / n
        )
    return float(values.mean() / np.sqrt(long_run / n))


def span(target, factors, lags=3):
    data = (
        pd.concat([target.rename("target"), factors], axis=1)
        .replace([np.inf, -np.inf], np.nan)
        .dropna()
    )
    y = data.pop("target").to_numpy(float)
    x = np.column_stack([np.ones(len(y)), data.to_numpy(float)])
    beta = np.linalg.solve(x.T @ x, x.T @ y)
    errors = y - x @ beta
    score = x * errors[:, None]
    meat = score.T @ score
    for lag in range(1, lags + 1):
        cross = score[lag:].T @ score[:-lag]
        meat += (1 - lag / (lags + 1)) * (cross + cross.T)
    inv = np.linalg.inv(x.T @ x)
    se = np.sqrt(np.diag(inv @ meat @ inv))
    critical = stats.t.ppf(0.975, len(y) - len(beta))
    return {
        "alpha": float(12 * beta[0]),
        "alpha_t": float(beta[0] / se[0]),
        "alpha_low": float(12 * (beta[0] - critical * se[0])),
        "alpha_high": float(12 * (beta[0] + critical * se[0])),
        "r2": float(
            1
            - errors @ errors
            / ((y - y.mean()) @ (y - y.mean()))
        ),
        "months": int(len(y)),
    }


def backtest(weights, returns, cost_bps, risk_free):
    """Independent event-loop implementation of the firm's monthly convention."""
    dates = returns.index
    targets = weights.reindex(columns=returns.columns).fillna(0.0)
    effective = dates.searchsorted(targets.index, side="right")
    decisions = {
        int(row): target
        for row, target in zip(effective, targets.to_numpy(float))
        if row < len(dates)
    }
    asset_returns = returns.fillna(0.0).to_numpy(float)
    rf = risk_free.reindex(dates).fillna(0.0).to_numpy(float)
    held = np.zeros(asset_returns.shape[1])
    net = np.zeros(len(dates))
    gross = np.zeros(len(dates))
    turnover = np.zeros(len(dates))
    for row in range(len(dates)):
        if row in decisions:
            turnover[row] = np.abs(decisions[row] - held).sum()
            held = decisions[row].copy()
        gross[row] = held @ asset_returns[row] + (1 - held.sum()) * rf[row]
        net[row] = gross[row] - turnover[row] * cost_bps / 10_000
        held = (
            held * (1 + asset_returns[row]) / (1 + net[row])
            if 1 + net[row] > 0
            else np.zeros_like(held)
        )
    net = pd.Series(net, index=dates)
    excess = net - pd.Series(rf, index=dates)
    growth = (1 + net).cumprod()
    return {
        "net": net,
        "annual_return": float(growth.iloc[-1] ** (12 / len(net)) - 1),
        "volatility": float(net.std(ddof=1) * np.sqrt(12)),
        "sharpe": float(excess.mean() / excess.std(ddof=1) * np.sqrt(12)),
        "max_drawdown": float((growth / growth.cummax() - 1).min()),
        "average_turnover": float(turnover.mean()),
    }


def target_table(panel, score):
    data = panel.loc[
        panel["score"].notna(), ["date", "company_id", "score"]
    ].sort_values(["date", "company_id"]).copy()
    if score:
        data["q"] = data.groupby("date")["score"].transform(
            lambda x: pd.qcut(x.rank(method="first"), 5, labels=False) + 1
        )
        data = data[data["q"] == 5]
    else:
        data = panel[["date", "company_id"]].sort_values(
            ["date", "company_id"]
        ).copy()
    data["weight"] = 1 / data.groupby("date")["company_id"].transform("count")
    return data[["date", "company_id", "weight"]].pivot(
        index="date", columns="company_id", values="weight"
    ).fillna(0.0)


def metric_block(portfolio, benchmark, risk_free):
    excess = portfolio - risk_free
    active = portfolio - benchmark
    return {
        "annual_return": float(
            (1 + portfolio).prod() ** (12 / len(portfolio)) - 1
        ),
        "benchmark_annual_return": float(
            (1 + benchmark).prod() ** (12 / len(benchmark)) - 1
        ),
        "sharpe": float(excess.mean() / excess.std(ddof=1) * np.sqrt(12)),
        "active_return": float(12 * active.mean()),
        "active_t": float(
            active.mean() / (active.std(ddof=1) / np.sqrt(len(active)))
        ),
    }


def main():
    panel = pd.read_parquet(CONTENT / "datasets/lessons/C8/research_panel.parquet")
    founders = pd.read_csv(
        CONTENT / "datasets/v1/research/founders.csv",
        parse_dates=["effective_on", "published_on"],
    )
    factors = pd.read_csv(
        CONTENT
        / "lessons/C8/C8.P1/part1/files/factors_monthly.csv",
        parse_dates=["date"],
    ).set_index("date")

    score = point_in_time_score(panel, founders)
    scored = panel.merge(score, on=["date", "company_id"], how="left")
    factor = factor_from_score(scored)
    complete = scored.loc[
        scored["score"].notna() & scored["next_return"].notna()
    ]
    ic = complete.groupby("date").apply(
        lambda group: group["score"].corr(
            group["next_return"], method="spearman"
        ),
        include_groups=False,
    )
    spanning = span(
        factor,
        factors[["MKT_RF", "SMB", "HML", "QUAL", "MOM"]],
    )
    fama = fama_macbeth(scored)

    signal_panel = pd.read_parquet(
        CONTENT / "datasets/lessons/C8/signal_panel.parquet"
    )
    returns = signal_panel.pivot(
        index="return_date", columns="company_id", values="next_return"
    ).sort_index()
    risk_free = factors["RF"].reindex(returns.index)
    portfolio = backtest(target_table(signal_panel, True), returns, 25.0, risk_free)
    benchmark = backtest(target_table(signal_panel, False), returns, 25.0, risk_free)
    gross = backtest(target_table(signal_panel, True), returns, 0.0, risk_free)
    active = portfolio["net"] - benchmark["net"]

    blocks = []
    start = 0
    while start + 24 + 6 <= len(returns):
        block = returns.index[start + 24 : start + 24 + 6]
        blocks.append(block)
        start += 6
    tests = pd.Index(np.concatenate(blocks))
    walk = metric_block(
        portfolio["net"].loc[tests],
        benchmark["net"].loc[tests],
        risk_free.loc[tests],
    )
    holdout = metric_block(
        portfolio["net"].iloc[-12:],
        benchmark["net"].iloc[-12:],
        risk_free.iloc[-12:],
    )

    expected = {
        "part1": {
            "scored_rows": int(len(score)),
            "family_companies": int(score["company_id"].nunique()),
            "formation_months": int(score["date"].nunique()),
            "ic_mean": float(ic.mean()),
            "ic_newey_t": newey_mean_t(ic.to_numpy()),
            "factor_mean_annual": float(12 * factor.mean()),
            "factor_newey_t": newey_mean_t(factor.to_numpy()),
            "fama_macbeth_coef": float(fama.mean()),
            "fama_macbeth_t": newey_mean_t(fama.to_numpy()),
            **spanning,
        },
        "part2": {
            "portfolio_annual_return": portfolio["annual_return"],
            "portfolio_volatility": portfolio["volatility"],
            "portfolio_sharpe": portfolio["sharpe"],
            "portfolio_max_drawdown": portfolio["max_drawdown"],
            "portfolio_turnover": portfolio["average_turnover"],
            "benchmark_annual_return": benchmark["annual_return"],
            "benchmark_sharpe": benchmark["sharpe"],
            "active_return": float(12 * active.mean()),
            "active_t": float(
                active.mean()
                / (active.std(ddof=1) / np.sqrt(len(active)))
            ),
            "cost_drag": gross["annual_return"] - portfolio["annual_return"],
        },
        "part3": {
            "walk_months": int(len(tests)),
            "walk_windows": int(len(blocks)),
            **{f"walk_{key}": value for key, value in walk.items()},
            **{f"holdout_{key}": value for key, value in holdout.items()},
            "adjusted_p": float(
                min(
                    1.0,
                    2 * stats.t.sf(abs(walk["active_t"]), len(tests) - 1),
                )
            ),
        },
    }

    assert expected["part1"]["scored_rows"] == 47199
    assert expected["part1"]["family_companies"] == 780
    assert expected["part1"]["formation_months"] == 65
    checks = {
        "ic_mean": (expected["part1"]["ic_mean"], 0.005776927336572324),
        "ic_t": (expected["part1"]["ic_newey_t"], 1.2948100291777394),
        "factor_mean": (
            expected["part1"]["factor_mean_annual"],
            0.008994082507973773,
        ),
        "alpha": (expected["part1"]["alpha"], 0.01089741588925394),
        "fama_t": (
            expected["part1"]["fama_macbeth_t"],
            0.701922209614227,
        ),
        "portfolio": (
            expected["part2"]["portfolio_annual_return"],
            0.09250537,
        ),
        "active": (expected["part2"]["active_return"], 0.0036507014966318876),
        "walk_active": (
            expected["part3"]["walk_active_return"],
            0.003091908292637149,
        ),
        "holdout_active": (
            expected["part3"]["holdout_active_return"],
            0.007597149224084575,
        ),
    }
    for name, (actual, target) in checks.items():
        assert np.isclose(actual, target, rtol=1e-7, atol=1e-10), (
            name,
            actual,
            target,
        )

    owned = [
        CONTENT / "lessons/C8/C8.P1",
        CONTENT / "reviews/c8_p1_publication_cut",
        CONTENT / "reviews/c8_p1_costed_active",
        CONTENT / "reviews/c8_p1_test_windows",
    ]
    for path in owned:
        for file in path.rglob("*"):
            if file.is_file() and file.suffix in {".md", ".yaml", ".py"}:
                assert "\u2014" not in file.read_text(), file

    OUT.write_text(json.dumps(expected, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(expected, indent=2))
    print(f"Wrote {OUT.relative_to(ROOT)}")
    print("No em dash found in C8.P1 player-facing files.")


if __name__ == "__main__":
    main()
