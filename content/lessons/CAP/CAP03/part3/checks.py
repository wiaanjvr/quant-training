import numpy as np
import pandas as pd

from qcheck import check, expect


PANEL = pd.read_parquet("research_panel.parquet")
FOUNDERS = pd.read_csv("founders.csv", parse_dates=["effective_on", "published_on"])
LIQUIDITY = pd.read_parquet("liquidity.parquet")
FIELDS = {
    "walk_forward_sharpe": "number", "permutation_p": "number",
    "holdout_candidate": ("sector_score", "winsorised_stake", "sector_rank"),
    "holdout_sharpe": "number", "evidence_of_skill": "bool",
    "aum_usd_m": "number", "variations_tried": "number",
    "primary_active_return": "number", "primary_cost": "number", "explanation": "text",
}


def state_reference():
    parts = []
    for date in sorted(PANEL["date"].unique()):
        known = FOUNDERS[FOUNDERS["published_on"] <= date].sort_values(
            ["effective_on", "published_on"], kind="stable"
        )
        last = known.groupby("company_id").tail(1)
        parts.append(last.assign(date=date)[
            ["date", "company_id", "founder_ceo", "founder_stake"]
        ])
    out = PANEL.merge(pd.concat(parts), on=["date", "company_id"], how="left")
    family = out[out["founder_stake"] > 0].copy()
    family["winsorised_stake"] = family.groupby("date")["founder_stake"].transform(
        lambda x: x.clip(x.quantile(0.01), x.quantile(0.99))
    )
    grouped = family.groupby(["date", "sector"])
    enough = grouped["winsorised_stake"].transform("count") >= 5
    family["sector_score"] = (
        (family["winsorised_stake"] - grouped["winsorised_stake"].transform("mean"))
        / grouped["winsorised_stake"].transform("std")
    ).where(enough)
    family["sector_rank"] = grouped["founder_stake"].transform(
        lambda x: x.rank(method="average", pct=True)
    ).where(enough)
    return out, family[
        ["date", "company_id", "winsorised_stake", "sector_score", "sector_rank"]
    ].sort_values(["date", "company_id"]).reset_index(drop=True)


def ref_walk(table, train, test, ppy=12):
    values = table.sort_index()
    earned = []
    choices = []
    for start in range(0, len(values) - train - test + 1, test):
        past = values.iloc[start:start + train]
        sd = past.std(ddof=1)
        score = past.mean() / sd
        candidates = score.index[score.notna() & sd.gt(1e-14)]
        if len(candidates) == 0:
            raise ValueError
        choice = score[candidates].idxmax()
        choices.append(choice)
        earned.extend(values.iloc[start + train:start + train + test][choice])
    values = np.asarray(earned, float)
    return choices, float(values.mean() / values.std(ddof=1) * np.sqrt(ppy))


@check("Target weights are the first-by-name quintile 5 at equal weights", concept="qr.backtest_engine",
       feedback="Rank a date's finite signal with the original row order, qcut to five groups, and weight only "
                "quintile 5. The definition says nothing about looking at next_return.")
def targets(s):
    dates = pd.to_datetime(["2040-01-31"] * 10)
    dataset = pd.DataFrame({"date": dates, "company_id": range(10), "ignored": range(10)})
    signals = pd.DataFrame({"date": dates, "company_id": range(9, -1, -1), "x": np.arange(10)})
    got = s.call("quintile_targets", dataset, signals, "x")
    expect.equal(got["company_id"].tolist(), [0, 1],
                 what="quintile 5 company ids after the sorted formation frame")
    expect.seq_close(got["weight"], [0.5, 0.5], tol=1e-12, what="equal Q5 weights")


@check("The dealing cost is commission, half spread and square-root impact",
       category="numerical", concept="qr.cost_models",
       feedback="Quantity is USD millions, ADV is USD millions per day, and the impact term is 10,000 times "
                "Y times daily volatility times the square root of Q divided by ADV.")
def costs(s):
    got = s.call("trade_cost_bps", 5.0, 100.0, 12.0, 0.03, 3.0, 0.5)
    expected = 3 + 6 + 1e4 * 0.5 * 0.03 * np.sqrt(5 / 100)
    expect.close(got, expected, kind="closed_form", what="trade_cost_bps(...)")
    values = s.call("trade_cost_bps", np.array([5.0, 20.0]), 100.0, 12.0, 0.03)
    expect.seq_close(values, [
        9 + 1e4 * 0.5 * 0.03 * np.sqrt(5 / 100),
        9 + 1e4 * 0.5 * 0.03 * np.sqrt(20 / 100),
    ], tol=1e-9, what="vector trade costs")


@check("Formation-date scores cannot change when future dated rows are appended", category="quality",
       concept="qr.look_ahead_bias", feedback="quintile_targets uses only date, company and the supplied signal "
                "at that date. next_return is not a feature or a weight rule.")
def targets_no_lookahead(s):
    dataset, signals = state_reference()
    s.expect_no_lookahead(
        "quintile_targets", dataset[["date", "company_id"]], signals,
        "winsorised_stake", probes=3, date_column="date", cut={1: "date"},
    )


@check("The full costed active study matches independent portfolio arithmetic", concept="qr.net_of_cost",
       feedback="Cost each candidate's own target turnover and compare its net series with the costed equal-weighted "
                "benchmark. Check the monthly gross-minus-cost convention rather than using a flat bps assumption.")
def full_costs(s):
    backtest = s.var("BACKTEST")
    expect.close(backtest["active"]["sector_score"].mean() * 12, 0.0004583, tol=2e-5,
                 what="primary annual net active return")
    expect.close(backtest["costs"]["sector_score"].mean() * 12, 0.006227, tol=2e-5,
                 what="primary annual trading cost")
    for name in ("sector_score", "winsorised_stake", "sector_rank"):
        expected = backtest["strategy_net"][name].to_numpy() - backtest["benchmark_net"].to_numpy()
        expect.seq_close(backtest["active"][name], expected, tol=1e-12,
                         what=f"candidate {name} net active arithmetic")


@check("Walk-forward selects on only the training block and keeps column tie order", category="numerical",
       concept="qr.walk_forward", feedback="At each start, compute the training Sharpe or mean-to-standard ratio, "
                "choose that column and only then append the following test rows. A test return cannot enter its choice.")
def walk_known(s):
    dates = pd.date_range("2042-01-31", periods=36, freq="ME")
    table = pd.DataFrame({
        "first": np.where(np.arange(36) < 18, 0.01, 0.02) + np.arange(36) % 3 / 1000,
        "second": np.where(np.arange(36) < 18, 0.02, -0.01) + np.arange(36) % 4 / 1000,
    }, index=dates)
    got = s.call("walk_forward", table, 12, 6)
    choices, sharpe = ref_walk(table, 12, 6)
    expect.equal(got["choices"], choices, what="walk_forward choices")
    expect.close(got["sharpe"], sharpe, kind="closed_form", what="walk_forward Sharpe")


@check("A supplied seed reproduces whole-row walk-forward permutations", category="quality",
       concept="stat.permutation_tests", feedback="Draw one row permutation per trial from rng and apply it to every "
                "candidate together. Do not use global NumPy random state or permute the columns independently.")
def permutations(s):
    rng = np.random.default_rng(20430101)
    table = pd.DataFrame(
        rng.normal(0, 0.02, (42, 3)),
        index=pd.date_range("2043-01-31", periods=42, freq="ME"),
        columns=["a", "b", "c"],
    )
    one = s.call("permuted_walk_forward", table, 18, 6, 12,
                 np.random.default_rng(20430102), 12)
    two = s.call("permuted_walk_forward", table, 18, 6, 12,
                 np.random.default_rng(20430102), 12)
    expect.seq_close(one, two, tol=1e-12, what="repeated seeded permutations")
    expect.true(not s.uses_global_random(within="permuted_walk_forward"),
                "permuted_walk_forward must draw only from its supplied rng.")


@check("FINDINGS contain the costed temporal and final-holdout result", concept="qr.out_of_sample_discipline",
       feedback="Use the first 53 monthly rows for walk-forward and holdout selection. The observed candidate "
                "may enter the final 12 only once, after that choice is fixed.")
def findings(s):
    found = s.findings(FIELDS)
    expect.close(found["walk_forward_sharpe"], -0.530112, kind="numerical",
                 what="FINDINGS['walk_forward_sharpe']")
    expect.close(found["permutation_p"], 0.921079, tol=0.002,
                 what="FINDINGS['permutation_p']")
    expect.equal(found["holdout_candidate"], "winsorised_stake",
                 what="FINDINGS['holdout_candidate']")
    expect.close(found["holdout_sharpe"], 0.360432, kind="numerical",
                 what="FINDINGS['holdout_sharpe']")
    expect.true(not found["evidence_of_skill"],
                "The permutation p-value does not support skill despite the short positive holdout.")
    expect.close(found["primary_active_return"], 0.0004583, tol=2e-5,
                 what="FINDINGS['primary_active_return']")


@check("The validation function itself enforces the fixed 53-plus-12 split", category="quality",
       concept="qr.out_of_sample_discipline", feedback="Call validation on the returned active table, not only "
                "on a constant created at import. The function must make the same selection and locked split.")
def validation_function(s):
    repeated = s.call("validation", s.var("BACKTEST")["active"])
    found = s.findings(FIELDS)
    for key in ("walk_forward_sharpe", "permutation_p", "holdout_sharpe", "holdout_candidate",
                "evidence_of_skill"):
        expect.equal(repeated[key], found[key], what=f"validation(BACKTEST['active'])[{key!r}]")


@check("The report separates method, temporal selection, holdout and Limitations",
       concept="qr.backtest_overfitting", feedback="Report the AUM, primary return and cost, walk-forward "
                "Sharpe, permutation p-value, selected holdout candidate and holdout Sharpe without calling any one "
                "a forecast.")
def report(s):
    found = s.findings(FIELDS)
    s.report(["Hypothesis", "Method", "Results", "Limitations"], min_words=20)
    s.expect_figures_reported({
        "the AUM": found["aum_usd_m"],
        "the primary annual active return": found["primary_active_return"],
        "the primary annual cost": found["primary_cost"],
        "the walk-forward Sharpe": found["walk_forward_sharpe"],
        "the permutation p-value": found["permutation_p"],
        "the holdout Sharpe": found["holdout_sharpe"],
    })


@check("Hidden check: a flat training block cannot manufacture a winner", hidden=True,
       category="edge", concept="qr.walk_forward", feedback="Only finite, non-zero-variation training columns "
                "are eligible. If none remains, raise ValueError rather than returning the first column.")
def hidden_flat(s):
    table = pd.DataFrame(0.01, index=pd.date_range("2044-01-01", periods=36), columns=["a", "b"])
    expect.raises(ValueError, s.fn("walk_forward"), table, 24, 6)


@check("Hidden check: target inputs are not changed", hidden=True, category="quality",
       concept="se.reproducibility", feedback="Sort and copy the candidate table before adding quintile or weight "
                "columns. The caller's panel and signal rows must survive unchanged.")
def hidden_mutation(s):
    dates = pd.to_datetime(["2045-01-31"] * 10)
    dataset = pd.DataFrame({"date": dates, "company_id": range(10)})
    signals = pd.DataFrame({"date": dates, "company_id": range(10), "x": range(10)})
    s.expect_no_mutation("quintile_targets", dataset, signals, "x")
