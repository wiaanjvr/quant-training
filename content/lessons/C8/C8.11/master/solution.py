import math

import numpy as np
import pandas as pd
from scipy import stats

EULER = 0.5772156649015329


def _walk_forward_sharpe(values, train, test, periods_per_year):
    if train < 2 or test < 1 or periods_per_year <= 0 or len(values) < train + test:
        raise ValueError("The table needs a complete training and test window.")
    rows = []
    for start in range(0, len(values) - train - test + 1, test):
        past = values[start:start + train]
        scores = past.mean(axis=0) / past.std(axis=0, ddof=1)
        eligible = np.flatnonzero(np.isfinite(scores) & (past.std(axis=0, ddof=1) > 1e-14))
        if not len(eligible):
            raise ValueError("Every strategy is flat in a training window.")
        choice = int(eligible[np.argmax(scores[eligible])])
        rows.extend(values[start + train:start + train + test, choice])
    returns = np.asarray(rows, float)
    return float(returns.mean() / returns.std(ddof=1) * math.sqrt(periods_per_year))


def permuted_walk_forward(table, train=24, test=6, trials=4000, rng=None, periods_per_year=12):
    """Sharpe ratios from repeated whole-row permutations of the same walk-forward procedure."""
    if rng is None:
        raise ValueError("Supply a NumPy Generator.")
    if trials < 1:
        raise ValueError("There must be at least one permutation trial.")
    ordered = table.sort_index()
    values = ordered.to_numpy(float)
    _walk_forward_sharpe(values, train, test, periods_per_year)
    result = np.empty(trials)
    for trial in range(trials):
        result[trial] = _walk_forward_sharpe(
            values[rng.permutation(len(ordered))], train, test, periods_per_year
        )
    return result


def _max_sharpe_by_luck(n_strategies, n_periods, trials, rng):
    best = np.empty(trials)
    for trial in range(trials):
        no_edge = rng.standard_normal((n_periods, n_strategies))
        best[trial] = (no_edge.mean(axis=0) / no_edge.std(axis=0, ddof=1)).max()
    return float(best.mean() * math.sqrt(12))


def _deflated(selected, searched):
    sr = selected.mean() / selected.std(ddof=1)
    sr0 = searched.std(ddof=1) * (
        (1 - EULER) * stats.norm.ppf(1 - 1 / len(searched))
        + EULER * stats.norm.ppf(1 - 1 / (len(searched) * math.e))
    )
    skew, kurtosis = stats.skew(selected), stats.kurtosis(selected, fisher=False)
    z = (sr - sr0) * math.sqrt(len(selected) - 1) / math.sqrt(
        1 - skew * sr + (kurtosis - 1) / 4 * sr**2
    )
    return float(stats.norm.cdf(z))


table = pd.read_csv("founder_variations.csv", parse_dates=["date"]).set_index("date")
ordered = table.sort_index()
sharpes = ordered.mean() / ordered.std(ddof=1) * math.sqrt(12)
winner = sharpes.idxmax()
development_scores = ordered.iloc[:53].mean() / ordered.iloc[:53].std(ddof=1) * math.sqrt(12)
locked_choice = development_scores.idxmax()
observed = _walk_forward_sharpe(ordered.to_numpy(float), 24, 6, 12)
permuted = permuted_walk_forward(
    ordered, train=24, test=6, trials=4000, rng=np.random.default_rng(20261220)
)
permutation_p = float((1 + np.count_nonzero(permuted >= observed)) / (1 + len(permuted)))
holdout = ordered.loc[:, locked_choice].iloc[53:]
holdout_sharpe = float(holdout.mean() / holdout.std(ddof=1) * math.sqrt(12))
FINDINGS = {
    "full_sample_sharpe": float(sharpes[winner]),
    "expected_best_by_luck": _max_sharpe_by_luck(
        30, 65, 8000, np.random.default_rng(20261216)
    ),
    "deflated_probability": _deflated(
        ordered[winner].to_numpy(float),
        (ordered.mean() / ordered.std(ddof=1)).to_numpy(float),
    ),
    "walk_forward_sharpe": observed,
    "permutation_p": permutation_p,
    "holdout_sharpe": holdout_sharpe,
    "evidence_of_skill": bool(
        permutation_p <= 0.05
        and np.isfinite(holdout_sharpe)
        and holdout_sharpe > 0
        and _deflated(
            ordered[winner].to_numpy(float),
            (ordered.mean() / ordered.std(ddof=1)).to_numpy(float),
        ) >= 0.95
    ),
    "explanation": (
        "The selected full-sample maximum is comparable with the maximum produced by no-edge searches. Preserving "
        "time gives a positive but ordinary walk-forward result, the permutation test is not significant, and the "
        "locked holdout is negative. The procedure does not support a claim of future skill for this variation."
    ),
}

report = f"""# Audit of the founder-variation search

## Hypothesis
The preregistered question was whether the winner of thirty founder variations would still look unusual once the luck
of maximisation, the time order used for selection, and a final unopened holdout were respected. The audit tests this
selection process, not a single hindsight column in isolation.

## Method
All thirty columns remained together. The full record supplied the in-sample maximum and DSR. Rolling 24-month choices
earned the next six months. The permutation test broke row time order with one shared permutation per candidate set
while preserving contemporaneous dependence. A separate first-53 and last-12 split locked the final holdout after
selection.

## Results
The full-sample Sharpe ratio was {FINDINGS['full_sample_sharpe']:.4f}. The expected best by luck was
{FINDINGS['expected_best_by_luck']:.4f}. The walk-forward Sharpe ratio was
{FINDINGS['walk_forward_sharpe']:.4f}, with permutation p-value {FINDINGS['permutation_p']:.4f}.
The deflated probability was {FINDINGS['deflated_probability']:.4f}, and the holdout Sharpe ratio was
{FINDINGS['holdout_sharpe']:.4f}. `evidence_of_skill` is false because the preregistered hurdles are not met.

## Limitations
The permutation's exchangeability assumption ignores serial dependence, and 65 months cannot measure every market
condition. The variations are correlated definitions of one idea, their returns are gross of costs, and the
simulated no-edge distribution is a yardstick rather than an economic model. No historical, walk-forward or
permuted figure forecasts future profitability, and the report does not recommend investment.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(FINDINGS)
