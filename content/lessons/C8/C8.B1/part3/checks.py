import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short


VARIATIONS = pd.read_csv(
    "vendor_variations.csv", parse_dates=["return_date"]
).set_index("return_date").sort_index()
PANEL = pd.read_csv("audit_panel.csv", parse_dates=["date", "return_date"])
FIELDS = {
    "vendor_sharpe": "number",
    "expected_best_by_luck": "number",
    "full_sample_sharpe": "number",
    "honest_net_sharpe": "number",
    "annual_cost": "number",
    "missing_delisted_company_months": "number",
    "premature_fact_company_months": "number",
    "walk_forward_sharpe": "number",
    "permutation_p": "number",
    "deflated_probability": "number",
    "holdout_sharpe": "number",
    "evidence_of_skill": "bool",
    "recommendation": ("do_not_allocate", "research_only"),
    "explanation": "text",
}
EULER = 0.5772156649015329


def reference_walk_values(values, train=24, test=6, periods=12):
    if train < 2 or test < 1 or periods <= 0 or len(values) < train + test:
        raise ValueError
    earned = []
    for start in range(0, len(values) - train - test + 1, test):
        block = values[start:start + train]
        sd = np.std(block, axis=0, ddof=1)
        score = np.mean(block, axis=0) / sd
        eligible = [i for i, value in enumerate(score) if np.isfinite(value) and sd[i] > 1e-14]
        if not eligible:
            raise ValueError
        choice = max(eligible, key=lambda i: (score[i], -i))
        earned.extend(values[start + train:start + train + test, choice])
    earned = np.asarray(earned)
    return float(earned.mean() / earned.std(ddof=1) * math.sqrt(periods))


def reference_walk(table, train=24, test=6, periods=12):
    return reference_walk_values(table.sort_index().to_numpy(float), train, test, periods)


def reference_permuted(table, train, test, trials, seed, periods=12):
    values = table.sort_index().to_numpy(float)
    rng = np.random.default_rng(seed)
    return np.asarray(
        [
            reference_walk_values(values[rng.permutation(len(values))], train, test, periods)
            for _ in range(trials)
        ]
    )


def reference_dsr(selected, searched):
    selected = np.asarray(selected, dtype=float)
    searched = np.asarray(searched, dtype=float)
    sample = selected.mean() / selected.std(ddof=1)
    threshold = searched.std(ddof=1) * (
        (1 - EULER) * stats.norm.ppf(1 - 1 / len(searched))
        + EULER * stats.norm.ppf(1 - 1 / (len(searched) * math.e))
    )
    centred = selected - selected.mean()
    skew = (centred**3).mean() / (centred**2).mean() ** 1.5
    kurtosis = (centred**4).mean() / (centred**2).mean() ** 2
    z = (sample - threshold) * math.sqrt(len(selected) - 1) / math.sqrt(
        1 - skew * sample + (kurtosis - 1) / 4 * sample**2
    )
    return float(stats.norm.cdf(z))


EXPECTED = {
    "vendor_sharpe": 3.0606240874676036,
    "expected_best_by_luck": 0.899,
    "full_sample_sharpe": 0.9489708372443226,
    "honest_net_sharpe": 0.17122517027316062,
    "annual_cost": 0.006540443674735228,
    "missing_delisted_company_months": 183,
    "premature_fact_company_months": 703,
    "walk_forward_sharpe": -0.5589757599051446,
    "permutation_p": 0.8937765558610348,
    "deflated_probability": 0.4196628815331117,
    "holdout_sharpe": -0.5748036284342778,
}


@check(
    "Walk-forward selection never trains on the test block",
    concept="qr.walk_forward",
    feedback="For each 24-row block choose one eligible column by its training Sharpe, earn only the following six rows, and advance six rows.",
)
def observed_walk(s):
    got = s.call("walk_forward", VARIATIONS, 24, 6, 12)
    expect.close(got, reference_walk(VARIATIONS), tol=1e-10, what="walk_forward(vendor_variations)")


@check(
    "Whole-row permutations preserve the full procedure and reproduce",
    concept="stat.permutation_tests",
    feedback="Draw one shared row permutation per trial, apply the fixed walk-forward rule and preserve the original column order for ties.",
)
def permutations(s):
    seed = 20261221
    got = s.call(
        "permuted_walk_forward",
        VARIATIONS.iloc[:36, :8],
        18,
        3,
        12,
        np.random.default_rng(seed),
        12,
    )
    expected = reference_permuted(VARIATIONS.iloc[:36, :8], 18, 3, 12, seed)
    expect.true(
        isinstance(got, np.ndarray) and got.ndim == 1 and len(got) == 12,
        f"Expected one 1D NumPy array; returned {short(got)}.",
    )
    expect.seq_close(got, expected, tol=1e-9, what="permuted_walk_forward")
    a = s.call(
        "permuted_walk_forward",
        VARIATIONS.iloc[:30, :6],
        12,
        3,
        4,
        np.random.default_rng(20261222),
        12,
    )
    b = s.call(
        "permuted_walk_forward",
        VARIATIONS.iloc[:30, :6],
        12,
        3,
        4,
        np.random.default_rng(20261222),
        12,
    )
    expect.seq_close(a, b, tol=0, what="same-seed permutations")
    expect.true(
        not s.uses_global_random(within="permuted_walk_forward"),
        "Draw only from the supplied rng, not global NumPy state.",
    )


@check(
    "The deflated Sharpe uses all searched trials and non-normal shape",
    category="numerical",
    concept="qr.backtest_overfitting",
    feedback="Compute the per-period selected Sharpe, an expected-maximum threshold from every searched Sharpe, then include skew and Pearson kurtosis in the normalised residual.",
)
def deflated(s):
    monthly = VARIATIONS.mean() / VARIATIONS.std(ddof=1)
    winner = monthly.idxmax()
    got = s.call(
        "deflated_probability",
        VARIATIONS[winner].to_numpy(float),
        monthly.to_numpy(float),
    )
    expect.close(
        got,
        reference_dsr(VARIATIONS[winner].to_numpy(float), monthly.to_numpy(float)),
        tol=1e-10,
        what="deflated_probability",
    )


@check(
    "The vendor and no-edge maxima are separated from the audited strategy",
    concept="qr.data_snooping",
    feedback="The first-24 maximum is the vendor claim; the no-edge expectation is a distribution over searches; the costed point-in-time strategy is a different audited figure.",
)
def maxima(s):
    found = s.findings(FIELDS, min_words=30)
    expect.close(found["vendor_sharpe"], EXPECTED["vendor_sharpe"], tol=1e-10)
    expect.close(found["full_sample_sharpe"], EXPECTED["full_sample_sharpe"], tol=1e-10)
    expect.close(found["expected_best_by_luck"], EXPECTED["expected_best_by_luck"], tol=0.02)
    expect.close(found["honest_net_sharpe"], EXPECTED["honest_net_sharpe"], tol=2e-9)


@check(
    "Temporal validation and the final holdout fail the written hurdles",
    concept="qr.out_of_sample_discipline",
    feedback="Use the observed walk-forward result, a plus-one permutation p-value and a holdout selected on rows 1 to 53 only. Do not average the in-sample, walk-forward and holdout figures.",
)
def validation(s):
    found = s.findings(FIELDS, min_words=30)
    for key in ("walk_forward_sharpe", "permutation_p", "deflated_probability", "holdout_sharpe"):
        tolerance = 0.0006 if key == "permutation_p" else 1e-9
        expect.close(found[key], EXPECTED[key], tol=tolerance, what=f"FINDINGS[{key!r}]")
    expect.true(not found["evidence_of_skill"], "The three preregistered skill hurdles are not met.")
    expect.equal(found["recommendation"], "do_not_allocate", what='FINDINGS["recommendation"]')


@check(
    "The evidence audit and liquidity cost figures survive into the final paper",
    concept="qr.cost_models",
    feedback="Rebuild Parts 1 and 2 rather than typing their earlier outputs; the final report links evidence, implementation and validation.",
)
def audit_chain(s):
    found = s.findings(FIELDS, min_words=30)
    expect.equal(
        int(found["missing_delisted_company_months"]),
        EXPECTED["missing_delisted_company_months"],
        what='FINDINGS["missing_delisted_company_months"]',
    )
    expect.equal(
        int(found["premature_fact_company_months"]),
        EXPECTED["premature_fact_company_months"],
        what='FINDINGS["premature_fact_company_months"]',
    )
    expect.close(found["annual_cost"], EXPECTED["annual_cost"], tol=2e-9, what='FINDINGS["annual_cost"]')


@check(
    "The report has the four audit sections and its computed figures",
    concept="qr.backtest_overfitting",
    feedback="Write Hypothesis, Method, Results and Limitations with the figures from FINDINGS. Use f-strings so that a report cannot drift from its computation.",
)
def report(s):
    found = s.findings(FIELDS, min_words=30)
    s.report(["Hypothesis", "Method", "Results", "Limitations"], min_words=30)
    s.expect_figures_reported(
        {
            "vendor's selected in-sample Sharpe ratio": found["vendor_sharpe"],
            "expected best by luck": found["expected_best_by_luck"],
            "full-sample maximum": found["full_sample_sharpe"],
            "honest net Sharpe ratio": found["honest_net_sharpe"],
            "missing delisted company-months": found["missing_delisted_company_months"],
            "company-months using facts before publication": found["premature_fact_company_months"],
            "annual liquidity costs": found["annual_cost"],
            "walk-forward Sharpe": found["walk_forward_sharpe"],
            "permutation p-value": found["permutation_p"],
            "deflated probability": found["deflated_probability"],
            "locked holdout Sharpe": found["holdout_sharpe"],
        }
    )


@check(
    "Inputs are not changed",
    category="quality",
    concept="se.unit_tests",
    feedback="Sort a copy and build shuffled arrays. The caller's date index and strategy columns must survive every audit rerun.",
)
def no_mutation(s):
    table = VARIATIONS.iloc[::-1].copy()
    s.expect_no_mutation(
        "permuted_walk_forward", table, 18, 6, 4, np.random.default_rng(20261223), 12
    )


@check(
    "Hidden check: out-of-order dates and another annualisation",
    hidden=True,
    category="edge",
    concept="qr.walk_forward",
    feedback="Sort on the index inside the helper and use periods_per_year rather than assuming the vendor table's monthly frequency.",
)
def hidden_dates(s):
    table = VARIATIONS.iloc[:42, :10].iloc[::-1]
    seed = 20261224
    got = s.call(
        "permuted_walk_forward",
        table,
        18,
        6,
        8,
        np.random.default_rng(seed),
        252,
    )
    expected = reference_permuted(table, 18, 6, 8, seed, 252)
    expect.seq_close(got, expected, tol=1e-9, what="reversed dated permutations")


@check(
    "Hidden check: a flat training block cannot manufacture a winner",
    hidden=True,
    category="edge",
    concept="qr.data_snooping",
    feedback="A finite Sharpe requires non-zero sample variation. Raise ValueError when every candidate in a training block is flat.",
)
def hidden_flat(s):
    table = pd.DataFrame(
        np.full((30, 3), 0.01),
        index=pd.date_range("2035-01-01", periods=30, freq="D"),
        columns=["a", "b", "c"],
    )
    expect.raises(
        ValueError,
        s.fn("permuted_walk_forward"),
        table,
        12,
        6,
        2,
        np.random.default_rng(20261225),
        252,
    )
