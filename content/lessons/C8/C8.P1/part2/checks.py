import numpy as np
import pandas as pd

from qcheck import backtest, check, expect, short

PANEL = pd.read_parquet("signal_panel.parquet")
FACTORS = pd.read_csv(
    "factors_monthly.csv", parse_dates=["date"]
).set_index("date")
FIELDS = {
    "cost_bps": "number",
    "portfolio_annual_return": "number",
    "portfolio_volatility": "number",
    "portfolio_sharpe": "number",
    "portfolio_max_drawdown": "number",
    "portfolio_turnover": "number",
    "benchmark_annual_return": "number",
    "benchmark_sharpe": "number",
    "active_return": "number",
    "active_t": "number",
    "cost_drag": "number",
    "limitations": "text",
}


def ref_factor_targets(panel):
    data = panel.loc[
        panel["score"].notna(), ["date", "company_id", "score"]
    ].sort_values(["date", "company_id"]).copy()
    quintile = data.groupby("date")["score"].transform(
        lambda x: pd.qcut(x.rank(method="first"), 5, labels=False) + 1
    )
    data = data[quintile == 5].copy()
    data["weight"] = 1 / data.groupby("date")["company_id"].transform("count")
    return data[["date", "company_id", "weight"]].reset_index(drop=True)


def ref_benchmark_targets(panel):
    data = panel[["date", "company_id"]].sort_values(
        ["date", "company_id"]
    ).copy()
    data["weight"] = 1 / data.groupby("date")["company_id"].transform("count")
    return data.reset_index(drop=True)


def ref_model(panel, factors, cost_bps):
    returns = panel.pivot(
        index="return_date", columns="company_id", values="next_return"
    ).sort_index()
    targets = ref_factor_targets(panel).pivot(
        index="date", columns="company_id", values="weight"
    ).fillna(0.0)
    benchmark = ref_benchmark_targets(panel).pivot(
        index="date", columns="company_id", values="weight"
    ).fillna(0.0)
    risk_free = pd.Series(factors["RF"]).reindex(returns.index)
    portfolio = backtest(
        targets,
        returns,
        cost_bps=cost_bps,
        periods_per_year=12,
        risk_free=risk_free,
    )
    bench = backtest(
        benchmark,
        returns,
        cost_bps=cost_bps,
        periods_per_year=12,
        risk_free=risk_free,
    )
    return {"portfolio": portfolio, "benchmark": bench, "active": portfolio["net"] - bench["net"]}


MODEL = ref_model(PANEL, FACTORS, 25.0)
GROSS = ref_model(PANEL, FACTORS, 0.0)


def faulty(same_row=False, zero_cost=False):
    def engine(
        weights,
        returns,
        cost_bps=0.0,
        lag=1,
        risk_free=None,
        periods_per_year=252,
    ):
        if same_row:
            weights = weights.copy()
            positions = returns.index
            weights.index = [
                positions[
                    max(0, positions.searchsorted(day, side="right") - 1)
                ]
                - pd.Timedelta(days=1)
                for day in weights.index
            ]
        return backtest(
            weights,
            returns,
            cost_bps=0.0 if zero_cost else cost_bps,
            lag=lag,
            risk_free=risk_free,
            periods_per_year=periods_per_year,
        )

    return engine


@check(
    "The top-quintile holdings are equal weighted and deterministic",
    concept="qr.backtest_engine",
    feedback="Filter finite scores, sort by date and company_id, rank first within each date, select quintile 5 and give each selected row one divided by that date's selected count.",
)
def targets(s):
    got = s.call("factor_targets", PANEL.sample(frac=1.0, random_state=4))
    ref = ref_factor_targets(PANEL)
    pd.testing.assert_frame_equal(
        got.sort_values(["date", "company_id"]).reset_index(drop=True),
        ref,
        check_exact=False,
        rtol=1e-9,
        atol=1e-12,
    )
    sums = got.groupby("date")["weight"].sum()
    expect.true(np.allclose(sums, 1.0), "Each date's factor weights must sum to one.")


@check(
    "The benchmark is the whole point-in-time universe",
    concept="qr.point_in_time_universe",
    feedback="One row per company in each date's panel, equal weighted; do not replace the historical universe with today's survivors.",
)
def benchmark(s):
    got = s.call("benchmark_targets", PANEL.sample(frac=1.0, random_state=5))
    ref = ref_benchmark_targets(PANEL)
    pd.testing.assert_frame_equal(
        got.sort_values(["date", "company_id"]).reset_index(drop=True),
        ref,
        check_exact=False,
        rtol=1e-9,
        atol=1e-12,
    )


@check(
    "No look-ahead in the factor holdings",
    concept="qr.look_ahead_bias",
    feedback="The auditor cuts the panel at formation dates. No holding or weight at a date may depend on a later date's scores or future return.",
)
def no_lookahead(s):
    columns = ["date", "company_id", "score", "sector"]
    s.expect_no_lookahead(
        "factor_targets", PANEL[columns].copy(), date_column="date"
    )


@check(
    "The pair is run through one event-ordered monthly engine",
    concept="qr.rebalance_timing",
    feedback="Pivot next_return by return_date, targets by formation date, then use the supplied RF and the same lag, period count and cost for both books.",
)
def model(s):
    got = s.call("costed_model", PANEL, FACTORS, 25.0)
    expect.true(
        isinstance(got, dict)
        and set(got) == {"portfolio", "benchmark", "active"},
        f"`costed_model` should return portfolio, benchmark and active; it returned {short(got)}.",
    )
    for key in (
        "annual_return",
        "volatility",
        "sharpe",
        "max_drawdown",
        "average_turnover",
    ):
        expect.close(
            got["portfolio"][key],
            MODEL["portfolio"][key],
            kind="numerical",
            what=f'costed_model(...)[\"portfolio\"][\"{key}\"]',
        )
        expect.close(
            got["benchmark"][key],
            MODEL["benchmark"][key],
            kind="numerical",
            what=f'costed_model(...)[\"benchmark\"][\"{key}\"]',
        )
    expect.seq_close(
        got["active"].to_numpy(float),
        MODEL["active"].to_numpy(float),
        tol=1e-9,
        what="costed active monthly return",
    )


@check(
    "FINDINGS: the 25-basis-point costed figures",
    concept="qr.net_of_cost",
    feedback="Report the engine's net annual return, volatility, Sharpe, drawdown and turnover, then annualise the mean monthly active return and calculate its classical t-statistic.",
)
def findings(s):
    found = s.findings(FIELDS)
    expected = {
        "portfolio_annual_return": MODEL["portfolio"]["annual_return"],
        "portfolio_volatility": MODEL["portfolio"]["volatility"],
        "portfolio_sharpe": MODEL["portfolio"]["sharpe"],
        "portfolio_max_drawdown": MODEL["portfolio"]["max_drawdown"],
        "portfolio_turnover": MODEL["portfolio"]["average_turnover"],
        "benchmark_annual_return": MODEL["benchmark"]["annual_return"],
        "benchmark_sharpe": MODEL["benchmark"]["sharpe"],
        "active_return": 12 * MODEL["active"].mean(),
        "active_t": MODEL["active"].mean()
        / (MODEL["active"].std(ddof=1) / np.sqrt(len(MODEL["active"]))),
    }
    expect.equal(found["cost_bps"], 25.0, what='FINDINGS["cost_bps"]')
    for key, value in expected.items():
        expect.close(found[key], value, kind="numerical", what=f'FINDINGS["{key}"]')


@check(
    "Costs reduce the annual return from the zero-cost run",
    concept="qr.cost_models",
    feedback="Run the same model at zero cost and subtract the 25-basis-point model's annual return. Do not subtract a fixed 25 basis points from the gross annual return.",
)
def cost_drag(s):
    found = s.findings(FIELDS)
    expected = GROSS["portfolio"]["annual_return"] - MODEL["portfolio"]["annual_return"]
    expect.close(found["cost_drag"], expected, kind="numerical", what='FINDINGS["cost_drag"]')


@check(
    "Three focused unit tests pass on the reviewed engine",
    concept="se.unit_tests",
    feedback="Write three `test_` functions worked out on tiny data: top quintile weights, next-row timing and a cost charged on turnover. Each must pass on the firm's engine.",
)
def tests_sound(s):
    tests = s.tests()
    expect.true(
        len(tests) >= 3,
        f"Write at least three test_ functions; I found {len(tests)}.",
    )
    failed = [
        (name, message)
        for name, ok, message in s.run_tests({"backtest": backtest})
        if not ok
    ]
    expect.true(not failed, f"These tests fail on the correct engine: {failed[:2]}.")


@check(
    "The tests catch a target that earns the decision row",
    concept="se.unit_tests",
    feedback="The timing test should assert that a target decided on a return row earns nothing until the following row.",
)
def catches_same_row(s):
    s.expect_tests_catch(
        "backtest",
        faulty(same_row=True),
        "lets a target earn the day of its decision",
    )


@check(
    "The tests catch an engine that ignores transaction cost",
    concept="se.unit_tests",
    feedback="The cost test should assert on the 100-basis-point trade from cash, not only on the gross return or a positive turnover value.",
)
def catches_cost(s):
    s.expect_tests_catch(
        "backtest",
        faulty(zero_cost=True),
        "ignores the turnover cost",
    )


@check(
    "The verdict does not equate a positive active return with evidence",
    concept="stat.economic_significance",
    feedback="The active return is a few tenths of a per cent with t-statistic near zero. A report must call this a historical description, not evidence of future edge.",
)
def weak_evidence(s):
    found = s.findings(FIELDS)
    expect.true(
        abs(found["active_t"]) < 1,
        "The 25-basis-point run's active t-statistic is about 0.32, not strong evidence.",
    )


@check(
    "report.md contains the costed figures and the required caveat",
    concept="se.reproducibility",
    feedback="Write the four sections and each computed portfolio, benchmark, active, drawdown and cost-drag figure from the code's values.",
)
def report(s):
    s.report(["Hypothesis", "Method", "Results", "Limitations"])
    s.expect_figures_reported(
        {
            "the portfolio annual return": MODEL["portfolio"]["annual_return"],
            "the benchmark annual return": MODEL["benchmark"]["annual_return"],
            "the active annual return": 12 * MODEL["active"].mean(),
            "the active t-statistic": MODEL["active"].mean()
            / (MODEL["active"].std(ddof=1) / np.sqrt(len(MODEL["active"]))),
            "the maximum drawdown": MODEL["portfolio"]["max_drawdown"],
            "the cost drag": GROSS["portfolio"]["annual_return"]
            - MODEL["portfolio"]["annual_return"],
        }
    )


@check(
    "The panel and factors are not changed",
    category="quality",
    concept="se.reproducibility",
    feedback="Pivot, sort and reindex copies; no target or backtest function may add columns or sort the caller's inputs in place.",
)
def no_mutation(s):
    s.expect_no_mutation("factor_targets", PANEL.head(20000).copy())
    s.expect_no_mutation("costed_model", PANEL.tail(20000).copy(), FACTORS.copy(), 10.0)


@check(
    "Hidden check: another non-negative cost on a late sample",
    hidden=True,
    category="correctness",
    concept="qr.net_of_cost",
    feedback="A hidden check changes the cost rate and uses another dated part of the panel. Recompute turnover and costs from those arguments rather than from the 25-basis-point reference.",
)
def other_cost(s):
    part = PANEL[PANEL["date"] >= "2025-01-31"].sample(frac=1.0, random_state=6)
    got = s.call("costed_model", part, FACTORS, 17.5)
    ref = ref_model(part, FACTORS, 17.5)
    for key in (
        "annual_return",
        "volatility",
        "sharpe",
        "max_drawdown",
        "average_turnover",
    ):
        expect.close(
            got["portfolio"][key],
            ref["portfolio"][key],
            kind="numerical",
            what=f"hidden portfolio[{key}]",
        )
    expect.seq_close(
        got["active"].to_numpy(float),
        ref["active"].to_numpy(float),
        tol=1e-9,
        what="hidden active",
    )


@check(
    "Hidden check: negative cost and a missing score date are refused or handled",
    hidden=True,
    category="edge",
    concept="qr.cost_models",
    feedback="A cost below zero has no transaction-cost meaning and should raise ValueError. An empty score date carries no factor target rather than a made-up holding.",
)
def invalid_and_empty(s):
    expect.raises(ValueError, s.fn("costed_model"), PANEL, FACTORS, -1.0)
    expect.raises(ValueError, s.fn("costed_model"), PANEL, FACTORS, np.nan)
    expect.raises(ValueError, s.fn("costed_model"), PANEL, FACTORS, np.inf)
    panel = PANEL.copy()
    panel.loc[panel["date"] == panel["date"].min(), "score"] = np.nan
    got = s.call("factor_targets", panel)
    expect.true(
        not (got["date"] == panel["date"].min()).any(),
        "A date with no finite score should not produce factor holdings.",
    )
