import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

TABLE = pd.read_csv("founder_variations.csv", parse_dates=["date"]).set_index("date")
EULER = 0.5772156649015329


def luck_truth(n, periods, periods_per_year):
    """Mean and standard deviation of the best sample Sharpe, from the t distribution."""
    x = np.linspace(-12, 12, 240001)
    density = n * stats.t.cdf(x, periods - 1) ** (n - 1) * stats.t.pdf(x, periods - 1)
    first = np.trapezoid(x * density, x)
    second = np.trapezoid(x * x * density, x)
    scale = math.sqrt(periods_per_year / periods)
    return first * scale, math.sqrt(second - first * first) * scale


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
    return sr, threshold, stats.norm.cdf(z)


def ref_wf(table, train, test):
    ordered = table.sort_index()
    if len(ordered) < train + test or train < 2 or test < 1:
        raise ValueError
    rows = []
    for start in range(0, len(ordered) - train - test + 1, test):
        past = ordered.iloc[start:start + train]
        scores = past.mean() / past.std(ddof=1)
        sds = past.std(ddof=1).to_numpy()
        candidates = [
            j for j, value in enumerate(scores.to_numpy())
            if np.isfinite(value) and sds[j] > 1e-14
        ]
        if not candidates:
            raise ValueError
        choice = max(candidates, key=lambda j: (scores.iloc[j], -j))
        future = ordered.iloc[start + train:start + train + test, choice]
        rows.append(pd.DataFrame({"choice": choice, "return": future.to_numpy()}, index=future.index))
    return pd.concat(rows)[["choice", "return"]]


def same_wf(s, table, train, test, label):
    got = s.call("walk_forward", table, train, test)
    ref = ref_wf(table, train, test)
    expect.true(isinstance(got, pd.DataFrame) and list(got.columns) == ["choice", "return"],
                f"`walk_forward({label})` should return exactly the columns choice and return; it returned {short(got)}.")
    expect.true(list(pd.DatetimeIndex(got.index)) == list(ref.index),
                f"`walk_forward({label})` should cover the test dates in chronological order.")
    expect.true(np.array_equal(got["choice"].to_numpy(int), ref["choice"].to_numpy()),
                f"`walk_forward({label})` selected the wrong column on at least one test month.")
    expect.true(np.allclose(got["return"].to_numpy(float), ref["return"].to_numpy()),
                f"`walk_forward({label})['return']` has the wrong held-out values.")


@check("The maximum by luck: 30 strategies and 65 months", concept="qr.data_snooping",
       feedback="For each trial, draw n_periods by n_strategies standard normal returns from rng, take the maximum "
                "sample Sharpe ratio across columns, then average the maxima and annualise.")
def luck(s):
    truth, sd = luck_truth(30, 65, 12)
    got = s.call("max_sharpe_by_luck", 30, 65, 4000, np.random.default_rng(20261217))
    expect.estimate(got, truth, sd / math.sqrt(4000),
                    what="max_sharpe_by_luck(30, 65, 4000, rng)")


@check("Other strategy counts, histories and daily returns", category="edge", concept="qr.backtest_overfitting",
       feedback="Use every argument as given; the number of strategies changes the winner distribution and "
                "periods_per_year changes only the square-root annualisation.")
def luck_other(s):
    truth, sd = luck_truth(5, 252, 252)
    got = s.call("max_sharpe_by_luck", 5, 252, 2000, np.random.default_rng(20261218),
                 periods_per_year=252)
    expect.estimate(got, truth, sd / math.sqrt(2000),
                    what="max_sharpe_by_luck(5, 252, 2000, rng, periods_per_year=252)")


@check("Luck simulation uses only its rng", category="quality", concept="qr.data_snooping",
       feedback="Draw every no-edge return from the supplied generator; the same seed must reproduce and a different "
                "seed must differ.")
def reproducible(s):
    s.expect_reproducible("max_sharpe_by_luck", 10, 24, 300)
    expect.true(not s.uses_global_random(within="max_sharpe_by_luck"),
                "`max_sharpe_by_luck` draws from a global random source; use the rng argument.")


@check("The founder table's best strategy, deflated for thirty trials", concept="qr.backtest_overfitting",
       feedback="Use the selected per-period Sharpe, the sample standard deviation of all thirty trial Sharpes in the "
                "multiple-testing threshold, and scipy skewness with Pearson kurtosis in the denominator.")
def dsr_founders(s):
    searched = TABLE.mean() / TABLE.std(ddof=1)
    selected = searched.idxmax()
    sr, threshold, dsr = ref_dsr(TABLE[selected], searched)
    got = s.call("deflated_sharpe", TABLE[selected].to_numpy(), searched.to_numpy())
    expect.true(isinstance(got, dict) and set(got) == {"sr", "sr0", "dsr"},
                f"`deflated_sharpe(...)` should return exactly sr, sr0 and dsr; it returned {short(got)}.")
    expect.close(got["sr"], sr, kind="numerical", what='deflated_sharpe(...)["sr"]')
    expect.close(got["sr0"], threshold, kind="numerical", what='deflated_sharpe(...)["sr0"]')
    expect.close(got["dsr"], dsr, kind="numerical", what='deflated_sharpe(...)["dsr"]')


@check("Deflated Sharpe on skewed, fat-tailed returns", category="edge", concept="qr.backtest_overfitting",
       feedback="Skewness and Pearson kurtosis enter the normalised difference: a hidden tail test cannot be answered "
                "by the normal-return shortcut.")
def dsr_tails(s):
    rng = np.random.default_rng(20261219)
    selected = 0.01 + 0.03 * rng.standard_t(4, 120) + 0.02 * rng.exponential(1, 120)
    searched = rng.normal(0.05, 0.1, 50)
    ref = ref_dsr(selected, searched)
    got = s.call("deflated_sharpe", list(selected), list(searched))
    expect.close(got["dsr"], ref[2], kind="numerical",
                 what="deflated_sharpe(skewed_returns, fifty_trial_sharpes)[\"dsr\"]")


@check("Walk forward: 24 months choose, 6 months hold", concept="qr.walk_forward",
       feedback="Sort by date; in each complete rolling window choose the first column with the largest finite training "
                "Sharpe and keep only the next test rows.")
def walk(s):
    same_wf(s, TABLE, 24, 6, "founder_variations, 24, 6")


@check("No look-ahead in the walk-forward choice", concept="qr.out_of_sample_discipline",
       feedback="Cutting the input at a test date must not change that date's choice; each choice may see only its "
                "training rows.")
def auditor(s):
    s.expect_no_lookahead("walk_forward", TABLE.copy(), 24, 1)


@check("Flat columns, ties and rows that arrive out of order", category="edge", concept="qr.walk_forward",
       feedback="Skip a flat training column, break equal Sharpe ratios by column order, and sort dates into a new "
                "object without reordering the columns.")
def flat(s):
    table = TABLE.iloc[:, :5].copy().iloc[::-1]
    table.iloc[:10, 0] = 0.0
    table.iloc[:, 3] = table.iloc[:, 4]
    same_wf(s, table, 12, 3, "five_columns_one_flat_reversed")


@check("Nothing passed in is changed", category="quality", concept="qr.walk_forward",
       feedback="Sort and transform copies; the caller's row order and values must survive every call.")
def no_mutation(s):
    table = TABLE.copy()
    s.expect_no_mutation("walk_forward", table, 24, 6)
    returns = TABLE.iloc[:, 0].to_numpy()
    sharpes = TABLE.mean().to_numpy()
    s.expect_no_mutation("deflated_sharpe", returns, sharpes)


@check("Every strategy can be flat in one training window", hidden=True, category="edge",
       concept="qr.walk_forward",
       feedback="A training block in which every strategy has zero or undefined variation cannot select a rule; raise "
                "ValueError rather than let nanargmax choose the last or the first column by accident.")
def all_flat(s):
    table = TABLE.iloc[:32, :2].copy()
    table.iloc[:24, :] = 0.0
    expect.raises(ValueError, s.fn("walk_forward"), table, 24, 6)
