import math

import numpy as np
import pandas as pd
from scipy import stats

from engine import backtest


def factor_targets(panel):
    data = panel.loc[
        panel["score"].notna(), ["date", "company_id", "score"]
    ].sort_values(["date", "company_id"]).copy()
    data["quintile"] = data.groupby("date")["score"].transform(
        lambda score: pd.qcut(score.rank(method="first"), 5, labels=False) + 1
    )
    selected = data[data["quintile"] == 5].copy()
    selected["weight"] = 1 / selected.groupby("date")[
        "company_id"
    ].transform("count")
    return selected[["date", "company_id", "weight"]].reset_index(drop=True)


def benchmark_targets(panel):
    data = panel[["date", "company_id"]].sort_values(
        ["date", "company_id"]
    ).copy()
    data["weight"] = 1 / data.groupby("date")["company_id"].transform("count")
    return data.reset_index(drop=True)


def costed_model(panel, factors, cost_bps=25.0):
    if not np.isfinite(cost_bps) or cost_bps < 0:
        raise ValueError("Trading costs cannot be negative.")
    returns = panel.pivot(
        index="return_date", columns="company_id", values="next_return"
    ).sort_index()
    risk_free = factors["RF"].reindex(returns.index)
    factor_weights = factor_targets(panel).pivot(
        index="date", columns="company_id", values="weight"
    ).fillna(0.0)
    benchmark_weights = benchmark_targets(panel).pivot(
        index="date", columns="company_id", values="weight"
    ).fillna(0.0)
    portfolio = backtest(
        factor_weights,
        returns,
        cost_bps=cost_bps,
        risk_free=risk_free,
        periods_per_year=12,
    )
    benchmark = backtest(
        benchmark_weights,
        returns,
        cost_bps=cost_bps,
        risk_free=risk_free,
        periods_per_year=12,
    )
    return {
        "portfolio": portfolio,
        "benchmark": benchmark,
        "active": portfolio["net"] - benchmark["net"],
    }


def _metrics(portfolio, benchmark, risk_free):
    portfolio = pd.Series(portfolio, dtype=float)
    benchmark = pd.Series(benchmark, dtype=float)
    excess = portfolio - pd.Series(risk_free, index=portfolio.index, dtype=float)
    active = portfolio - benchmark
    if len(portfolio) < 3:
        raise ValueError("At least three return dates are required.")
    if np.isclose(excess.std(ddof=1), 0) or np.isclose(active.std(ddof=1), 0):
        raise ValueError("A metric's sample standard deviation is zero.")
    return {
        "annual_return": float((1 + portfolio).prod() ** (12 / len(portfolio)) - 1),
        "benchmark_annual_return": float(
            (1 + benchmark).prod() ** (12 / len(benchmark)) - 1
        ),
        "sharpe": float(
            excess.mean() / excess.std(ddof=1) * math.sqrt(12)
        ),
        "active_return": float(12 * active.mean()),
        "active_t": float(
            active.mean() / (active.std(ddof=1) / math.sqrt(len(active)))
        ),
    }


def _aligned(portfolio, benchmark, risk_free):
    data = pd.concat(
        [
            pd.Series(portfolio).rename("portfolio"),
            pd.Series(benchmark).rename("benchmark"),
            pd.Series(risk_free).rename("risk_free"),
        ],
        axis=1,
    ).dropna()
    return data.sort_index()


def walk_forward_record(
    portfolio, benchmark, risk_free, train=24, test=6, expanding=True
):
    """Concatenate complete non-overlapping test blocks after temporal windows."""
    if train < 2 or test < 1:
        raise ValueError("Each training and test window needs valid minimum sizes.")
    data = _aligned(portfolio, benchmark, risk_free)
    test_dates = []
    windows = 0
    for start in range(0, len(data) - train - test + 1, test):
        if expanding:
            training = data.iloc[: start + train]
        else:
            training = data.iloc[start : start + train]
        future = data.iloc[start + train : start + train + test]
        if len(training) < train or future.empty:
            continue
        test_dates.extend(future.index)
        windows += 1
    if not test_dates:
        raise ValueError("No complete walk-forward window fits the data.")
    selected = data.loc[pd.Index(test_dates)]
    metrics = _metrics(
        selected["portfolio"], selected["benchmark"], selected["risk_free"]
    )
    return {
        "months": int(len(selected)),
        "windows": int(windows),
        "annual_return": metrics["annual_return"],
        "benchmark_annual_return": metrics["benchmark_annual_return"],
        "sharpe": metrics["sharpe"],
        "active_return": metrics["active_return"],
        "active_t": metrics["active_t"],
    }


def locked_holdout(portfolio, benchmark, risk_free, months=12):
    """Return metrics only for the final aligned holdout."""
    if months < 3:
        raise ValueError("The holdout needs at least three monthly returns.")
    data = _aligned(portfolio, benchmark, risk_free)
    if len(data) < months:
        raise ValueError("There are too few aligned returns for the holdout.")
    tail = data.iloc[-months:]
    return _metrics(tail["portfolio"], tail["benchmark"], tail["risk_free"])


def adjust_p(active_t, n, trials=1):
    """Two-sided active-return p-value with a complete Bonferroni trial count."""
    if n <= 2:
        raise ValueError("At least three observations are required.")
    if not isinstance(trials, int) or isinstance(trials, bool) or trials < 1:
        raise ValueError("trials must be a positive integer.")
    raw = 2 * stats.t.sf(abs(active_t), n - 1)
    return float(min(1.0, trials * raw))


panel = pd.read_parquet("signal_panel.parquet")
factors = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index(
    "date"
)
model = costed_model(panel, factors, 25.0)
portfolio = model["portfolio"]["net"]
benchmark = model["benchmark"]["net"]
active = model["active"]
risk_free = factors["RF"].reindex(portfolio.index)
walk = walk_forward_record(portfolio, benchmark, risk_free, 24, 6, True)
holdout = locked_holdout(portfolio, benchmark, risk_free, 12)
adjusted_p = adjust_p(walk["active_t"], walk["months"], 1)
FINDINGS = {
    "cost_bps": 25.0,
    "trial_count": 1,
    "full_annual_return": model["portfolio"]["annual_return"],
    "full_active_return": float(12 * active.mean()),
    "full_active_t": float(active.mean() / (active.std(ddof=1) / math.sqrt(len(active)))),
    "walk_forward_months": walk["months"],
    "walk_forward_windows": walk["windows"],
    "walk_forward_annual_return": walk["annual_return"],
    "walk_forward_benchmark_return": walk["benchmark_annual_return"],
    "walk_forward_sharpe": walk["sharpe"],
    "walk_forward_active_return": walk["active_return"],
    "walk_forward_active_t": walk["active_t"],
    "adjusted_p": adjusted_p,
    "holdout_annual_return": holdout["annual_return"],
    "holdout_active_return": holdout["active_return"],
    "holdout_active_t": holdout["active_t"],
    "supported": bool(
        adjusted_p <= 0.05 and holdout["active_return"] > 0
    ),
    "limitations": (
        "The simulation and these factor definitions were explored in earlier lessons. This report demonstrates "
        "a locked pipeline on one path, not fresh independent evidence or a forecast of future investment results."
    ),
}

report = f"""# Investment committee founder-factor model

## Hypothesis
The preregistered founder-score quintile is expected to earn a positive next-month active return from a
point-in-time family-ownership signal, after both books pay 25 basis points on one-way turnover. The test did
not permit a change of quintile, weights or cost after seeing its holdout.

## Method
The full-sample active return describes all 65 costed monthly decisions. The temporal record concatenates
six non-overlapping six-month tests that follow expanding 24-month development windows. The final 12 months
are reported separately as a locked holdout. The rule is fixed throughout; no test result selects a factor.

## Results
The full costed annual return was {FINDINGS['full_annual_return']:.6f} and its annual active return was
{FINDINGS['full_active_return']:.6f} with t-statistic {FINDINGS['full_active_t']:.4f}. Across
{FINDINGS['walk_forward_months']} walk-forward test months the portfolio compounded at
{FINDINGS['walk_forward_annual_return']:.6f} a year, with Sharpe ratio
{FINDINGS['walk_forward_sharpe']:.6f}. Walk-forward active return was
{FINDINGS['walk_forward_active_return']:.6f} a year with t-statistic
{FINDINGS['walk_forward_active_t']:.4f}. The locked holdout active return was
{FINDINGS['holdout_active_return']:.6f} with t-statistic {FINDINGS['holdout_active_t']:.4f}.

## Multiple testing
This project declared {FINDINGS['trial_count']} fixed specification, so the Bonferroni-adjusted p-value
was {FINDINGS['adjusted_p']:.6f}. The data and related founder definitions were explored in earlier lessons,
which means this demonstration is not pristine independent evidence. Any extra quintile, weighting or cost
rule inspected after the result would have to join the trial count, and the consumed test would not be sealed.

## Limitations
The adjusted walk-forward p-value is ordinary and the active t-statistics are small. The screening history is
simulated, prices are a single path, and 25-basis-point costs do not represent every liquidity state. The
positive locked holdout is only 12 months and cannot be used for further tuning. None of these figures forecasts
future profitability, proves an economic premium or recommends a client allocation.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(FINDINGS)
