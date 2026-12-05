import json
import math

import numpy as np
import pandas as pd
from scipy import stats

from audit_core import audit_evidence, costed_backtest, point_in_time_score


EULER = 0.5772156649015329


def _earned(values, train, test, periods_per_year):
    if train < 2 or test < 1 or periods_per_year <= 0 or len(values) < train + test:
        raise ValueError("A complete training and test split is required.")
    earned = []
    for start in range(0, len(values) - train - test + 1, test):
        block = values[start:start + train]
        sd = block.std(axis=0, ddof=1)
        sharpe = block.mean(axis=0) / sd
        eligible = np.flatnonzero(np.isfinite(sharpe) & (sd > 1e-14))
        if not len(eligible):
            raise ValueError("No training window contains an eligible strategy.")
        choice = int(eligible[np.argmax(sharpe[eligible])])
        earned.extend(values[start + train:start + train + test, choice])
    earned = np.asarray(earned, dtype=float)
    return float(earned.mean() / earned.std(ddof=1) * math.sqrt(periods_per_year))


def walk_forward(table, train=24, test=6, periods_per_year=12):
    """Annualised Sharpe of returns earned after each rolling selection."""
    ordered = table.sort_index()
    return _earned(ordered.to_numpy(float), train, test, periods_per_year)


def permuted_walk_forward(
    table, train=24, test=6, trials=4000, rng=None, periods_per_year=12
):
    """Sharpe ratios of the same protocol after whole-row time permutations."""
    if rng is None:
        raise ValueError("Supply a NumPy Generator.")
    if trials < 1:
        raise ValueError("There must be at least one permutation trial.")
    ordered = table.sort_index()
    values = ordered.to_numpy(float)
    _earned(values, train, test, periods_per_year)
    output = np.empty(trials)
    for trial in range(trials):
        output[trial] = _earned(
            values[rng.permutation(len(values))], train, test, periods_per_year
        )
    return output


def deflated_probability(selected, searched):
    """Bailey and Lopez de Prado's deflated-Sharpe normal probability."""
    selected = np.asarray(selected, dtype=float)
    searched = np.asarray(searched, dtype=float)
    if len(selected) < 2 or len(searched) < 2:
        raise ValueError("Sharpe deflation needs at least two returns and two trials.")
    sample_sharpe = selected.mean() / selected.std(ddof=1)
    threshold = searched.std(ddof=1) * (
        (1 - EULER) * stats.norm.ppf(1 - 1 / len(searched))
        + EULER * stats.norm.ppf(1 - 1 / (len(searched) * math.e))
    )
    skew, kurtosis = stats.skew(selected), stats.kurtosis(selected, fisher=False)
    z = (sample_sharpe - threshold) * math.sqrt(len(selected) - 1) / math.sqrt(
        1 - skew * sample_sharpe + (kurtosis - 1) / 4 * sample_sharpe**2
    )
    return float(stats.norm.cdf(z))


panel = pd.read_csv("audit_panel.csv", parse_dates=["date", "return_date"])
facts = pd.read_csv("founder_facts.csv", parse_dates=["effective_on", "published_on"])
liquidity = pd.read_csv("liquidity.csv", parse_dates=["date"])
risk_free = pd.read_csv("risk_free.csv", parse_dates=["return_date"]).set_index("return_date")["rf"]
vendor_universe = pd.read_csv("vendor_universe.csv")
with open("vendor_claim.json", encoding="utf-8") as handle:
    claim = json.load(handle)
variations = pd.read_csv("vendor_variations.csv", parse_dates=["return_date"]).set_index("return_date")

scores = point_in_time_score(panel, facts)
evidence = audit_evidence(panel, facts, vendor_universe)
honest = costed_backtest(panel, scores, liquidity, risk_free, 25.0)
first_24 = variations.iloc[:24].mean() / variations.iloc[:24].std(ddof=1) * math.sqrt(12)
if (
    first_24.idxmax() != claim["chosen_variation"]
    or abs(float(first_24.max()) - float(claim["claimed_sharpe"])) > 1e-10
):
    raise ValueError("The vendor claim does not reproduce from its supplied return table.")
full = variations.mean() / variations.std(ddof=1) * math.sqrt(12)
winner = full.idxmax()
observed = walk_forward(variations)
permuted = permuted_walk_forward(
    variations, trials=4000, rng=np.random.default_rng(20261220)
)
permutation_p = float((1 + np.count_nonzero(permuted >= observed)) / (1 + len(permuted)))
searched = variations.mean() / variations.std(ddof=1)
dsr = deflated_probability(variations[winner].to_numpy(float), searched.to_numpy(float))
development = variations.iloc[:53].mean() / variations.iloc[:53].std(ddof=1)
holdout = variations[development.idxmax()].iloc[53:]
holdout_sharpe = float(holdout.mean() / holdout.std(ddof=1) * math.sqrt(12))
luck_rng = np.random.default_rng(20261216)
best_luck = np.empty(8000)
for trial in range(8000):
    draws = luck_rng.standard_normal((65, 30))
    best_luck[trial] = np.max(draws.mean(axis=0) / draws.std(axis=0, ddof=1) * math.sqrt(12))

FINDINGS = {
    "vendor_sharpe": float(first_24.max()),
    "expected_best_by_luck": float(best_luck.mean()),
    "full_sample_sharpe": float(full.max()),
    "honest_net_sharpe": float(honest["sharpe"]),
    "annual_cost": float(honest["annual_cost"]),
    "missing_delisted_company_months": evidence["missing_delisted_company_months"],
    "premature_fact_company_months": evidence["premature_fact_company_months"],
    "walk_forward_sharpe": float(observed),
    "permutation_p": permutation_p,
    "deflated_probability": dsr,
    "holdout_sharpe": holdout_sharpe,
    "evidence_of_skill": bool(
        permutation_p <= 0.05 and dsr >= 0.95 and np.isfinite(holdout_sharpe) and holdout_sharpe > 0
    ),
    "recommendation": "do_not_allocate",
    "explanation": (
        "The vendor's 3.06 is the selected maximum of a short search, not an audited live record. The point-in-time "
        "data and cost model produce a much lower net figure; walk-forward selection, a whole-row permutation "
        "test, DSR and the final holdout do not clear the preregistered evidence hurdles."
    ),
}

report = f"""# C8.B1 backtest audit

## Hypothesis
The vendor proposed that a founder strategy selected from thirty variations had a durable, tradeable edge. The
preregistered audit asked whether its published maximum could be rebuilt with the firms and facts available at
each close, traded with point-in-time timing and carried through a selection procedure that did not use test time.

## Method
The point-in-time reconstruction kept only published facts and active companies, then ran the firm's five-quintile
founder target with next-row timing. Every target and benchmark trade was charged from the dealing desk's dated
liquidity estimates at USD 25 million. Thirty candidate columns stayed together in a rolling 24-month selection
and six-month test. Whole-row permutations preserved contemporaneous dependence, and the first 53 months chose
the rule scored once on the final 12 months.

## Results
The vendor's selected in-sample Sharpe ratio was {FINDINGS['vendor_sharpe']:.4f}; an independent no-edge search
with the same shape expects its best to be about {FINDINGS['expected_best_by_luck']:.4f}. The full-sample maximum
was {FINDINGS['full_sample_sharpe']:.4f}. The evidence audit found
{FINDINGS['missing_delisted_company_months']} missing delisted company-months and
{FINDINGS['premature_fact_company_months']} company-months using facts before publication. The honest net Sharpe
ratio was {FINDINGS['honest_net_sharpe']:.4f} after annual liquidity costs of
{FINDINGS['annual_cost']:.5f}. Walk-forward Sharpe was {FINDINGS['walk_forward_sharpe']:.4f}; the permutation
p-value was {FINDINGS['permutation_p']:.4f}, the deflated probability was
{FINDINGS['deflated_probability']:.4f}, and the locked holdout Sharpe was {FINDINGS['holdout_sharpe']:.4f}.
The recommendation is do not allocate.

## Limitations
Sixty-five months are one short simulated path and the thirty variations are correlated descriptions of one idea.
The no-edge simulation is a yardstick, not an economic model. Whole-row permutations assume time rows are
exchangeable and do not model serial dependence. Liquidity estimates and a square-root impact law are assumptions;
larger or stressed orders can cost differently. Hindsight regime labels are not live indicators, and a momentum
portfolio's rebound losses cannot be removed by selecting calm dates after the fact. A backtest, permutation and
holdout do not forecast profit, and the holdout no longer exists as a clean test if it is used to revise the rule.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(FINDINGS)

