import json
from pathlib import Path

import numpy as np
import pandas as pd

from qcheck import check, expect


FIELDS = {
    "rows": "number", "months": "number", "companies": "number", "delisted_companies": "number",
    "variations_tried": "number", "primary_ic": "number", "primary_ic_t": "number",
    "factor_alpha": "number", "factor_alpha_t": "number", "holm_p": "number",
    "qual_loading": "number", "aum_usd_m": "number", "primary_active_return": "number",
    "primary_cost": "number", "walk_forward_sharpe": "number", "permutation_p": "number",
    "holdout_candidate": ("sector_score", "winsorised_stake", "sector_rank"),
    "holdout_sharpe": "number", "evidence_of_skill": "bool",
    "explanation": "text",
}


@check("One command writes all four reproducible artifacts", concept="se.reproducibility",
       feedback="run_study must write protocol.md, research_dataset.parquet, audit.json and report.md "
                "from one top-level call and no hidden state.")
def artifacts(s):
    for name in ("protocol.md", "research_dataset.parquet", "audit.json", "report.md"):
        expect.true(Path(name).is_file(), f"The one-command run did not write {name}.")
    saved = pd.read_parquet("research_dataset.parquet")
    expect.equal([saved.shape[0], saved["date"].nunique(), saved["company_id"].nunique()],
                 [121902, 65, 2000], what="saved point-in-time panel")
    audit = json.loads(Path("audit.json").read_text(encoding="utf-8"))
    expect.equal(audit, {
        "rows": 121902, "months": 65, "companies": 2000, "delisted_companies": 142,
        "delisted_rows": 5329, "unknown_founder_rows": 2, "duplicate_keys": 0,
    }, what="audit.json")


@check("A fresh run_study call recreates the deliverables from the frozen inputs", category="quality",
       concept="se.reproducibility", feedback="Call run_study on a new output directory and compare its findings "
                "and four artifacts with the module-level run. Correct constants alone do not make the command work.")
def callable_run(s):
    output = Path("review_run")
    repeated = s.call("run_study", str(output))
    found = s.findings(FIELDS)
    for key in found:
        actual = repeated[key]
        if isinstance(found[key], (int, float)) and not isinstance(found[key], bool):
            expect.close(actual, found[key], rel=1e-10, tol=1e-12, what=f"review run {key}")
        else:
            expect.equal(actual, found[key], what=f"review run {key}")
    for name in ("protocol.md", "research_dataset.parquet", "audit.json", "report.md"):
        expect.true((output / name).is_file(), f"Fresh run did not write {name}.")


@check("The reproducibility manifest fixes inputs, outputs and seed", category="quality",
       concept="se.reproducibility", feedback="REPRODUCIBILITY names the four frozen inputs, the four "
                "artifacts and seed 20261205 exactly; a rerun cannot silently change the protocol.")
def manifest(s):
    found = s.var("REPRODUCIBILITY")
    expect.equal(found, {
        "seed": 20261205,
        "inputs": ["screening.db", "founders.csv", "factors_monthly.csv", "liquidity.parquet"],
        "artifacts": ["protocol.md", "research_dataset.parquet", "audit.json", "report.md"],
    }, what="REPRODUCIBILITY")


@check("FINDINGS carry the full point-in-time and spanning evidence", concept="qr.factor_spanning",
       feedback="The primary factor fields must be the sector_score evidence after the library and Holm "
                "correction; the rows and companies come from audit_dataset, not hand-entered report text.")
def findings_data(s):
    found = s.findings(FIELDS)
    expect.equal([found["rows"], found["months"], found["companies"], found["delisted_companies"],
                   found["variations_tried"]], [121902, 65, 2000, 142, 3],
                  what="FINDINGS universe and search counts")
    expect.close(found["primary_ic"], 0.0057769273, kind="numerical", what="primary IC")
    expect.close(found["primary_ic_t"], 1.294810, kind="numerical", what="primary Newey-West t")
    expect.close(found["factor_alpha"], 0.010897416, kind="numerical", what="factor alpha")
    expect.close(found["factor_alpha_t"], 0.344915, kind="numerical", what="factor alpha t")
    expect.close(found["holm_p"], 0.9903188, tol=1e-5, what="Holm-adjusted p")
    expect.close(found["qual_loading"], 0.3380376, kind="numerical", what="quality loading")


@check("FINDINGS preserve the cost, temporal and locked-holdout results", concept="qr.walk_forward",
       feedback="Use the costed active series at 25m, the first 53 rows for development and walk-forward "
                "permutations, and the final 12 rows only after the holdout choice is fixed.")
def findings_validation(s):
    found = s.findings(FIELDS)
    expect.close(found["primary_active_return"], 0.0004583, tol=2e-5,
                 what="primary annual net active return")
    expect.close(found["primary_cost"], 0.006227, tol=2e-5, what="primary annual trading cost")
    expect.close(found["walk_forward_sharpe"], -0.530112, kind="numerical",
                 what="walk-forward Sharpe")
    expect.close(found["permutation_p"], 0.921079, tol=0.002, what="permutation p")
    expect.equal(found["holdout_candidate"], "winsorised_stake", what="holdout candidate")
    expect.close(found["holdout_sharpe"], 0.360432, kind="numerical", what="holdout Sharpe")
    expect.true(not found["evidence_of_skill"],
                "The adjusted factor evidence and permutation test do not support a skill claim.")


@check("The report contains every required section and figure beside Limitations",
       concept="qr.backtest_overfitting", feedback="report.md must state the same findings in all six named "
                "sections, distinguish the in-sample and temporal results from the final holdout, and never "
                "present a historical statistic as a forecast.")
def report(s):
    found = s.findings(FIELDS)
    s.report([
        "Hypothesis", "Data and point in time", "Method", "Results", "Limitations", "Reproducibility",
    ], min_words=20)
    s.expect_figures_reported({
        "the primary IC": found["primary_ic"], "the primary IC t": found["primary_ic_t"],
        "the factor alpha": found["factor_alpha"], "the factor alpha t": found["factor_alpha_t"],
        "the Holm p": found["holm_p"], "the quality loading": found["qual_loading"],
        "the AUM": found["aum_usd_m"], "the net active return": found["primary_active_return"],
        "the annual cost": found["primary_cost"], "the walk-forward Sharpe": found["walk_forward_sharpe"],
        "the permutation p": found["permutation_p"], "the holdout Sharpe": found["holdout_sharpe"],
    })
    text = Path("report.md").read_text(encoding="utf-8").lower()
    expect.true(len(text.split()) >= 180, "report.md must contain at least 180 words.")
    expect.true("not a forecast" in text and "simulated" in text and "limit" in text,
                "The report must name the simulation and that none of its figures is a forecast.")


@check("The platform's own tests pass on its reviewed functions", concept="se.unit_tests",
       feedback="Each test must build the smallest dated or cost case it needs and assert the specified "
                "publication, survivorship, spread and multiple-testing behaviour.")
def tests_pass(s):
    s.expect_tests_pass()


@check("The tests catch a founder join dated by effective_on", category="quality", concept="qr.look_ahead_bias",
       feedback="A publication-date test must request the day before and the day after publication. A join on "
                "effective_on returns a value one test must reject.")
def catches_effective_date(s):
    def faulty(panel, founders):
        states = []
        for date in sorted(panel["date"].unique()):
            known = founders[founders["effective_on"] <= date].sort_values(["effective_on", "published_on"])
            states.append(
                known.groupby("company_id").tail(1).assign(date=date)[
                    ["date", "company_id", "founder_ceo", "founder_stake"]
                ]
            )
        state = pd.concat(states)
        return panel.merge(state, on=["date", "company_id"], how="left")
    s.expect_tests_catch("build_dataset", faulty, "uses effective_on before publication")


@check("The tests catch a current-survivors-only universe", category="quality",
       concept="qr.survivorship_bias", feedback="Assert that a false survivor row remains, not merely that "
                "the current rows have the expected number of columns.")
def catches_survivors(s):
    from cap03_platform import build_dataset as correct

    def faulty(panel, founders):
        return correct(panel[panel["survivor"]], founders)
    s.expect_tests_catch("build_dataset", faulty, "drops later-delisted companies")


@check("The tests catch a cost model that omits half the spread", category="quality", concept="qr.cost_models",
       feedback="Test a case with zero impact and a non-zero spread so that omitting spread/2 changes the exact result.")
def catches_spread(s):
    def faulty(quantity, adv, spread, daily_vol, commission_bps=3.0, impact_coef=0.5):
        return commission_bps + 1e4 * impact_coef * np.asarray(daily_vol) * np.sqrt(
            np.asarray(quantity) / np.asarray(adv)
        )
    s.expect_tests_catch("trade_cost_bps", faulty, "omits half the bid-ask spread")


@check("Hidden check: invalid Holm p-values are rejected", hidden=True, category="edge",
       concept="stat.multiple_testing", feedback="Adjusted p-values must be finite numbers in [0, 1]; reject an "
                "empty mapping, NaN or a negative value instead of publishing a false adjustment.")
def hidden_holm(s):
    expect.raises(ValueError, s.fn("holm_adjust"), {})
    expect.raises(ValueError, s.fn("holm_adjust"), {"x": np.nan})
    expect.raises(ValueError, s.fn("holm_adjust"), {"x": -0.01})


@check("Hidden check: zero ADV is not treated as infinite capacity", hidden=True, category="edge",
       concept="qr.cost_models", feedback="The square-root impact term requires positive average daily value. "
                "Raise ValueError when ADV is zero, instead of dividing and returning infinity.")
def hidden_adv(s):
    expect.raises(ValueError, s.fn("trade_cost_bps"), 1.0, 0.0, 10.0, 0.02)
