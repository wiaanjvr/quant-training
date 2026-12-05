import numpy as np
import pandas as pd
from scipy import stats

from qcheck import backtest, check, expect, short

PANEL = pd.read_parquet("signal_panel.parquet")
FACTORS = pd.read_csv(
    "factors_monthly.csv", parse_dates=["date"]
).set_index("date")
FIELDS = {
    "cost_bps": "number",
    "trial_count": "number",
    "full_annual_return": "number",
    "full_active_return": "number",
    "full_active_t": "number",
    "walk_forward_months": "number",
    "walk_forward_windows": "number",
    "walk_forward_annual_return": "number",
    "walk_forward_benchmark_return": "number",
    "walk_forward_sharpe": "number",
    "walk_forward_active_return": "number",
    "walk_forward_active_t": "number",
    "adjusted_p": "number",
    "holdout_annual_return": "number",
    "holdout_active_return": "number",
    "holdout_active_t": "number",
    "supported": "bool",
    "limitations": "text",
}


def targets(panel):
    data = panel.loc[
        panel["score"].notna(), ["date", "company_id", "score"]
    ].sort_values(["date", "company_id"]).copy()
    data["q"] = data.groupby("date")["score"].transform(
        lambda x: pd.qcut(x.rank(method="first"), 5, labels=False) + 1
    )
    data = data[data["q"] == 5].copy()
    data["weight"] = 1 / data.groupby("date")["company_id"].transform("count")
    return data[["date", "company_id", "weight"]].reset_index(drop=True)


def benchmark_targets(panel):
    data = panel[["date", "company_id"]].sort_values(
        ["date", "company_id"]
    ).copy()
    data["weight"] = 1 / data.groupby("date")["company_id"].transform("count")
    return data.reset_index(drop=True)


def ref_model(panel):
    returns = panel.pivot(
        index="return_date", columns="company_id", values="next_return"
    ).sort_index()
    wide = targets(panel).pivot(
        index="date", columns="company_id", values="weight"
    ).fillna(0.0)
    every = benchmark_targets(panel).pivot(
        index="date", columns="company_id", values="weight"
    ).fillna(0.0)
    risk_free = FACTORS["RF"].reindex(returns.index)
    portfolio = backtest(
        wide, returns, 25.0, risk_free=risk_free, periods_per_year=12
    )
    benchmark = backtest(
        every, returns, 25.0, risk_free=risk_free, periods_per_year=12
    )
    return portfolio, benchmark, risk_free


def ref_metrics(portfolio, benchmark, risk_free):
    excess = portfolio - risk_free
    active = portfolio - benchmark
    return {
        "annual_return": (1 + portfolio).prod() ** (12 / len(portfolio)) - 1,
        "benchmark_annual_return": (1 + benchmark).prod()
        ** (12 / len(benchmark))
        - 1,
        "sharpe": excess.mean() / excess.std(ddof=1) * np.sqrt(12),
        "active_return": 12 * active.mean(),
        "active_t": active.mean()
        / (active.std(ddof=1) / np.sqrt(len(active))),
    }


PORTFOLIO, BENCHMARK, RF = ref_model(PANEL)


def ref_walk(portfolio, benchmark, risk_free, train=24, test=6, expanding=True):
    data = pd.concat(
        [
            portfolio.rename("p"),
            benchmark.rename("b"),
            risk_free.rename("r"),
        ],
        axis=1,
    ).dropna().sort_index()
    blocks = []
    for start in range(0, len(data) - train - test + 1, test):
        if expanding:
            development = data.iloc[: start + train]
        else:
            development = data.iloc[start : start + train]
        assert len(development) >= train
        blocks.append(data.iloc[start + train : start + train + test])
    selected = pd.concat(blocks)
    metrics = ref_metrics(selected["p"], selected["b"], selected["r"])
    return {"months": len(selected), "windows": len(blocks), **metrics}


WALK = ref_walk(PORTFOLIO["net"], BENCHMARK["net"], RF)
TAIL = ref_metrics(
    PORTFOLIO["net"].iloc[-12:],
    BENCHMARK["net"].iloc[-12:],
    RF.iloc[-12:],
)
ADJUSTED_P = min(
    1.0,
    2 * stats.t.sf(abs(WALK["active_t"]), WALK["months"] - 1),
)


@check(
    "The six complete expanding windows yield 36 temporal test months",
    concept="qr.walk_forward",
    feedback="Align by date, sort, and take complete test blocks after expanding 24-month histories. Do not overlap the six-month test blocks or mix development rows into the reported metrics.",
)
def walk(s):
    got = s.call(
        "walk_forward_record",
        PORTFOLIO["net"].iloc[::-1],
        BENCHMARK["net"].sample(frac=1.0, random_state=7),
        RF.iloc[::-1],
        24,
        6,
        True,
    )
    expect.equal(int(got["months"]), 36, what="walk_forward_record['months']")
    expect.equal(int(got["windows"]), 6, what="walk_forward_record['windows']")
    for key, value in WALK.items():
        if key not in ("months", "windows"):
            expect.close(got[key], value, kind="numerical", what=f"walk['{key}']")


@check(
    "The final 12 months form one locked holdout",
    concept="qr.out_of_sample_discipline",
    feedback="Align the three Series and sort the dates before taking the last 12 rows. Compute returns, Sharpe and active t only from that untouched tail.",
)
def holdout(s):
    got = s.call(
        "locked_holdout",
        PORTFOLIO["net"].iloc[::-1],
        BENCHMARK["net"],
        RF.sample(frac=1.0, random_state=8),
        12,
    )
    expect.equal(set(got), set(TAIL), what="locked_holdout keys")
    for key, value in TAIL.items():
        expect.close(got[key], value, kind="numerical", what=f"holdout['{key}']")


@check(
    "Bonferroni counts the complete declared search",
    concept="stat.multiple_testing",
    feedback="Compute the two-sided t p-value with n-1 degrees of freedom, multiply it by the positive integer trial count, and cap at one.",
)
def p_values(s):
    expect.close(
        s.call("adjust_p", 2.1, 40, 1),
        2 * stats.t.sf(2.1, 39),
        kind="closed_form",
        what="adjust_p(2.1, 40, 1)",
    )
    expect.close(
        s.call("adjust_p", 2.1, 40, 10),
        min(1.0, 20 * stats.t.sf(2.1, 39)),
        kind="closed_form",
        what="adjust_p(2.1, 40, 10)",
    )
    expect.raises(ValueError, s.fn("adjust_p"), 1.0, 2, 1)
    expect.raises(ValueError, s.fn("adjust_p"), 1.0, 20, 0)


@check(
    "FINDINGS reproduce full, temporal and locked figures",
    concept="se.reproducibility",
    feedback="Use the same costed Part 2 run for the full result, six walk-forward windows and final 12 months. Annualise monthly means by 12 and standardise the sample mean over ddof=1 standard deviation.",
)
def figures(s):
    found = s.findings(FIELDS)
    expect.equal(found["cost_bps"], 25.0, what='FINDINGS["cost_bps"]')
    expect.equal(int(found["trial_count"]), 1, what='FINDINGS["trial_count"]')
    expect.close(
        found["full_annual_return"],
        PORTFOLIO["annual_return"],
        kind="numerical",
        what='FINDINGS["full_annual_return"]',
    )
    active = PORTFOLIO["net"] - BENCHMARK["net"]
    expect.close(
        found["full_active_return"],
        12 * active.mean(),
        kind="numerical",
        what='FINDINGS["full_active_return"]',
    )
    expect.close(
        found["full_active_t"],
        active.mean() / (active.std(ddof=1) / np.sqrt(len(active))),
        kind="numerical",
        what='FINDINGS["full_active_t"]',
    )
    expect.equal(
        int(found["walk_forward_months"]),
        36,
        what='FINDINGS["walk_forward_months"]',
    )
    expect.equal(
        int(found["walk_forward_windows"]),
        6,
        what='FINDINGS["walk_forward_windows"]',
    )
    for key in (
        "walk_forward_annual_return",
        "walk_forward_benchmark_return",
        "walk_forward_sharpe",
        "walk_forward_active_return",
        "walk_forward_active_t",
    ):
        reference_key = key.removeprefix("walk_forward_")
        if reference_key == "benchmark_return":
            reference_key = "benchmark_annual_return"
        expect.close(
            found[key],
            WALK[reference_key],
            kind="numerical",
            what=f'FINDINGS["{key}"]',
        )
    expect.close(
        found["adjusted_p"],
        ADJUSTED_P,
        kind="numerical",
        what='FINDINGS["adjusted_p"]',
    )


@check(
    "The locked holdout follows the same costed path",
    concept="qr.out_of_sample_discipline",
    feedback="Do not reset weights at the holdout start or recompute a different target. The last 12 returns are a locked tail of the same costed model.",
)
def holdout_findings(s):
    found = s.findings(FIELDS)
    expect.close(
        found["holdout_annual_return"],
        TAIL["annual_return"],
        kind="numerical",
        what='FINDINGS["holdout_annual_return"]',
    )
    expect.close(
        found["holdout_active_return"],
        TAIL["active_return"],
        kind="numerical",
        what='FINDINGS["holdout_active_return"]',
    )
    expect.close(
        found["holdout_active_t"],
        TAIL["active_t"],
        kind="numerical",
        what='FINDINGS["holdout_active_t"]',
    )


@check(
    "The support rule is driven by the p-value and the locked holdout",
    concept="qr.backtest_overfitting",
    feedback="A factor is supported only when the adjusted walk-forward p is at most 0.05 and the holdout's active return is positive. This result meets neither evidence standard as a whole.",
)
def support(s):
    found = s.findings(FIELDS)
    expected = bool(
        ADJUSTED_P <= 0.05 and TAIL["active_return"] > 0
    )
    expect.true(
        bool(found["supported"]) == expected,
        "supported must follow the preregistered adjusted-p and holdout rule.",
    )
    expect.true(
        not found["supported"],
        "The ordinary temporal p-value cannot support this factor even though the short holdout is positive.",
    )


@check(
    "report.md separates full, temporal, trial-count and holdout evidence",
    concept="se.reproducibility",
    feedback="Write all five named sections with the cost, full and walk-forward figures, adjusted p-value, holdout figures and an explicit Limitations statement. Do not call a historical figure a forecast.",
)
def report(s):
    found = s.findings(FIELDS)
    s.report(
        ["Hypothesis", "Method", "Results", "Multiple testing", "Limitations"]
    )
    s.expect_figures_reported(
        {
            "the full active return": 12
            * (PORTFOLIO["net"] - BENCHMARK["net"]).mean(),
            "the walk-forward annual return": WALK["annual_return"],
            "the walk-forward active return": WALK["active_return"],
            "the walk-forward active t-statistic": WALK["active_t"],
            "the adjusted p-value": ADJUSTED_P,
            "the holdout active return": TAIL["active_return"],
            "the holdout active t-statistic": TAIL["active_t"],
        }
    )


@check(
    "Series and risk-free inputs are not changed",
    category="quality",
    concept="se.reproducibility",
    feedback="Sort aligned copies for every evaluation; the dated input Series must keep their values, indices and order.",
)
def no_mutation(s):
    s.expect_no_mutation(
        "walk_forward_record",
        PORTFOLIO["net"].iloc[::-1].copy(),
        BENCHMARK["net"].copy(),
        RF.copy(),
        24,
        6,
        True,
    )
    s.expect_no_mutation(
        "locked_holdout",
        PORTFOLIO["net"].copy(),
        BENCHMARK["net"].copy(),
        RF.copy(),
        12,
    )


@check(
    "Hidden check: another frequency and rolling training window",
    hidden=True,
    category="edge",
    concept="qr.walk_forward",
    feedback="A hidden check uses misaligned dates and a fixed training window. Work from the common dates, use the supplied window and test sizes, and do not assume monthly pandas offsets.",
)
def other_windows(s):
    rng = np.random.default_rng(20261231)
    dates = pd.date_range("2030-01-01", periods=42, freq="D")
    portfolio = pd.Series(rng.normal(0.001, 0.02, 42), index=dates).iloc[::-1]
    benchmark = pd.Series(rng.normal(0.0005, 0.018, 42), index=dates)
    risk_free = pd.Series(0.0001, index=dates)
    got = s.call("walk_forward_record", portfolio, benchmark, risk_free, 12, 4, False)
    ref = ref_walk(portfolio, benchmark, risk_free, 12, 4, False)
    for key, value in ref.items():
        expect.close(
            got[key], value, kind="numerical", what=f"fixed-window walk['{key}']"
        )


@check(
    "Hidden check: malformed splits and a flat tail are refused",
    hidden=True,
    category="edge",
    concept="qr.out_of_sample_discipline",
    feedback="A complete set needs enough observations and non-zero variation for Sharpe and active t. Raise ValueError for short holdouts, impossible windows or a flat selected tail rather than returning an infinite or zero statistic.",
)
def invalid(s):
    dates = pd.date_range("2035-01-31", periods=16, freq="ME")
    p = pd.Series(0.01, index=dates)
    b = pd.Series(0.0, index=dates)
    r = pd.Series(0.0, index=dates)
    expect.raises(ValueError, s.fn("walk_forward_record"), p, b, r, 12, 5, True)
    expect.raises(ValueError, s.fn("locked_holdout"), p, b, r, 8)
    expect.raises(ValueError, s.fn("locked_holdout"), p, b.iloc[:-2], r, 4)
