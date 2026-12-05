import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

TABLE = pd.read_csv("founder_variations.csv", parse_dates=["date"]).set_index("date").sort_index()
FIELDS = {
    "full_sample_sharpe": "number",
    "expected_best_by_luck": "number",
    "deflated_probability": "number",
    "walk_forward_sharpe": "number",
    "permutation_p": "number",
    "holdout_sharpe": "number",
    "evidence_of_skill": "bool",
    "explanation": "text",
}
EULER = 0.5772156649015329


def ref_walk_values(values, train, test, periods_per_year):
    if train < 2 or test < 1 or len(values) < train + test or periods_per_year <= 0:
        raise ValueError
    earned = []
    for start in range(0, len(values) - train - test + 1, test):
        past = values[start:start + train]
        sd = np.std(past, axis=0, ddof=1)
        score = np.mean(past, axis=0) / sd
        candidates = [j for j, value in enumerate(score) if np.isfinite(value) and sd[j] > 1e-14]
        if not candidates:
            raise ValueError
        winner = max(candidates, key=lambda j: (score[j], -j))
        earned.extend(values[start + train:start + train + test, winner])
    x = np.asarray(earned, float)
    return float(x.mean() / x.std(ddof=1) * math.sqrt(periods_per_year))


def ref_walk(table, train, test, periods_per_year):
    return ref_walk_values(table.sort_index().to_numpy(float), train, test, periods_per_year)


def ref_permuted(table, train, test, trials, seed, periods_per_year=12):
    ordered = table.sort_index()
    values = ordered.to_numpy(float)
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(trials):
        permutation = rng.permutation(len(ordered))
        out.append(ref_walk_values(values[permutation], train, test, periods_per_year))
    return np.asarray(out)


def ref_dsr(selected, searched):
    x = np.asarray(selected, float)
    srs = np.asarray(searched, float)
    sr = x.mean() / x.std(ddof=1)
    threshold = srs.std(ddof=1) * (
        (1 - EULER) * stats.norm.ppf(1 - 1 / len(srs))
        + EULER * stats.norm.ppf(1 - 1 / (len(srs) * math.e))
    )
    centred = x - x.mean()
    skew = (centred**3).mean() / (centred**2).mean() ** 1.5
    kurtosis = (centred**4).mean() / (centred**2).mean() ** 2
    z = (sr - threshold) * math.sqrt(len(x) - 1) / math.sqrt(
        1 - skew * sr + (kurtosis - 1) / 4 * sr * sr
    )
    return float(stats.norm.cdf(z))


def luck_truth():
    x = np.linspace(-12, 12, 240001)
    density = 30 * stats.t.cdf(x, 64) ** 29 * stats.t.pdf(x, 64)
    return float(np.trapezoid(x * density, x) * math.sqrt(12 / 65))


def expected_fields():
    observed = ref_walk(TABLE, 24, 6, 12)
    permuted = ref_permuted(TABLE, 24, 6, 4000, 20261220)
    full = TABLE.mean() / TABLE.std(ddof=1) * math.sqrt(12)
    winner = full.idxmax()
    development = TABLE.iloc[:53].mean() / TABLE.iloc[:53].std(ddof=1)
    holdout_choice = development.idxmax()
    holdout = TABLE[holdout_choice].iloc[53:]
    return {
        "full_sample_sharpe": float(full.max()),
        "expected_best_by_luck": luck_truth(),
        "deflated_probability": ref_dsr(
            TABLE[winner].to_numpy(), (TABLE.mean() / TABLE.std(ddof=1)).to_numpy()
        ),
        "walk_forward_sharpe": observed,
        "permutation_p": float(
            (1 + np.count_nonzero(permuted >= observed)) / (1 + len(permuted))
        ),
        "holdout_sharpe": float(holdout.mean() / holdout.std(ddof=1) * math.sqrt(12)),
    }


@check("The permutation preserves the whole walk-forward selection procedure", concept="qr.walk_forward",
       feedback="One shared row permutation is applied to all columns, then the same 24-row choice and six-row hold is "
                "repeated. Do not fit on the permuted test rows or permute columns independently.")
def exact_permutation(s):
    seed = 20261221
    got = s.call(
        "permuted_walk_forward", TABLE.iloc[:36, :8], 18, 3, 12,
        np.random.default_rng(seed), periods_per_year=12,
    )
    ref = ref_permuted(TABLE.iloc[:36, :8], 18, 3, 12, seed)
    expect.true(isinstance(got, np.ndarray) and got.ndim == 1 and len(got) == 12,
                f"`permuted_walk_forward(...)` should return one 1D NumPy array of length trials; returned {short(got)}.")
    expect.seq_close(got, ref, tol=1e-9, what="permuted_walk_forward(...)[trial]")


@check("The same seed reproduces, without global random state", category="quality", concept="qr.data_snooping",
       feedback="Draw one row permutation from the supplied rng on every trial. A fresh generator with the same seed "
                "must reproduce the result.")
def reproducible(s):
    s.expect_reproducible("permuted_walk_forward", TABLE.iloc[:30, :6], 18, 3, 4,
                          periods_per_year=12)
    expect.true(not s.uses_global_random(within="permuted_walk_forward"),
                "`permuted_walk_forward` draws from global NumPy random state; use rng.")


@check("Walk-forward windows and periods-per-year are parameters, not constants", category="edge",
       concept="qr.walk_forward",
       feedback="Use the supplied train, test and annualisation arguments. The first eligible maximum keeps original "
                "column order, even on a synthetic table.")
def other_windows(s):
    dates = pd.bdate_range("2030-01-01", periods=45)
    rng = np.random.default_rng(20261222)
    table = pd.DataFrame(rng.normal(0, 0.02, (45, 4)), index=dates,
                         columns=["z", "a", "m", "b"])
    got = s.call("permuted_walk_forward", table, 12, 4, 20,
                 np.random.default_rng(20261223), periods_per_year=252)
    ref = ref_permuted(table, 12, 4, 20, 20261223, periods_per_year=252)
    expect.seq_close(got, ref, tol=1e-9, what="permuted_walk_forward(other_windows)[trial]")


@check("FINDINGS: luck, deflation and the untouched walk-forward result", concept="qr.backtest_overfitting",
       feedback="Reproduce the largest full-sample Sharpe, the no-edge expected best, the DSR for all 30 trial Sharpes "
                "and the temporal walk-forward Sharpe before any permutation.")
def findings_search(s):
    found = s.findings(FIELDS)
    expected = expected_fields()
    expect.close(found["full_sample_sharpe"], expected["full_sample_sharpe"], kind="numerical",
                 what='FINDINGS["full_sample_sharpe"]')
    expect.close(found["expected_best_by_luck"], expected["expected_best_by_luck"], tol=0.02,
                 what='FINDINGS["expected_best_by_luck"]')
    expect.close(found["deflated_probability"], expected["deflated_probability"], kind="numerical",
                 what='FINDINGS["deflated_probability"]')
    expect.close(found["walk_forward_sharpe"], expected["walk_forward_sharpe"], kind="numerical",
                 what='FINDINGS["walk_forward_sharpe"]')


@check("FINDINGS: the seed-locked permutation p-value and final holdout", concept="qr.data_snooping",
       feedback="Use seed 20261220 for 4,000 whole-row permutations and the plus-one count. Select the holdout column "
                "on the first 53 rows only, then score its final 12.")
def findings_validation(s):
    found = s.findings(FIELDS)
    expected = expected_fields()
    expect.close(found["permutation_p"], expected["permutation_p"], tol=0.0005,
                 what='FINDINGS["permutation_p"]')
    expect.close(found["holdout_sharpe"], expected["holdout_sharpe"], kind="numerical",
                 what='FINDINGS["holdout_sharpe"]')


@check("The verdict follows all three evidence hurdles", concept="qr.out_of_sample_discipline",
       feedback="A claim of skill requires a significant permutation p (at most 0.05), a positive finite holdout "
                "and a DSR probability of at least 0.95. The audited founder search meets none of these.")
def verdict(s):
    found = s.findings(FIELDS)
    expect.true(not found["evidence_of_skill"],
                "The audit's permutation p is not significant, its DSR is below 0.95 and its holdout is negative.")


@check("report.md separates in-sample, temporal and final-holdout evidence", concept="qr.backtest_overfitting",
       feedback="Write all four named sections. Include full-sample, expected-by-luck, walk-forward, permutation, DSR "
                "and holdout figures and state limitations without presenting any as a forecast.")
def report(s):
    expected = expected_fields()
    found = s.findings(FIELDS)
    s.report(["Hypothesis", "Method", "Results", "Limitations"])
    s.expect_figures_reported({
        "the full-sample Sharpe ratio": expected["full_sample_sharpe"],
        "the expected best by luck": found["expected_best_by_luck"],
        "the walk-forward Sharpe ratio": expected["walk_forward_sharpe"],
        "the permutation p-value": expected["permutation_p"],
        "the deflated probability": expected["deflated_probability"],
        "the holdout Sharpe ratio": expected["holdout_sharpe"],
    })


@check("The table is not changed", category="quality", concept="qr.out_of_sample_discipline",
       feedback="Build a sorted copy and shuffled tables; the caller's dates, row order and returns must survive.")
def no_mutation(s):
    s.expect_no_mutation("permuted_walk_forward", TABLE.iloc[::-1].copy(), 12, 3, 3,
                          np.random.default_rng(20261224), 12)


@check("Hidden check: out-of-order dates and a daily frequency", hidden=True, category="correctness",
       concept="qr.walk_forward",
       feedback="Sort the dated rows in a copy, and annualise with the supplied periods_per_year rather than assuming "
                "the founder table's monthly frequency.")
def hidden_dates(s):
    table = TABLE.iloc[:42, :10].iloc[::-1]
    seed = 20261225
    got = s.call("permuted_walk_forward", table, 18, 6, 8,
                 np.random.default_rng(seed), periods_per_year=252)
    expect.seq_close(got, ref_permuted(table, 18, 6, 8, seed, 252), tol=1e-9,
                     what="permuted_walk_forward(reversed_daily_data)[trial]")


@check("Hidden check: every strategy is flat in a training window", hidden=True, category="edge",
       concept="qr.data_snooping",
       feedback="A block with no finite training Sharpe ratio has no selectable rule; raise ValueError instead of "
                "manufacturing a winner from a NaN.")
def hidden_flat(s):
    table = pd.DataFrame(0.01, index=pd.date_range("2034-01-01", periods=30, freq="D"),
                         columns=["a", "b", "c"])
    expect.raises(
        ValueError, s.fn("permuted_walk_forward"), table, 12, 6, 3,
        np.random.default_rng(20261226), 12,
    )
