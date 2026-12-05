from qcheck import check, expect


@check("A candidate score is proposed", id="e1", concept="ml.transaction_anomalies")
def candidate(s):
    got = s.var("candidate_score")
    expect.true(isinstance(got, (int, float)) and got > 0.70,
                "Set candidate_score above 0.70 so the candidate can be compared with the baseline.")


@check("The naive baseline is named", id="e2", concept="ml.portfolio_clustering")
def baseline(s):
    got = s.var("baseline_score")
    expect.true(got == 0.70, "Set baseline_score to 0.70, the naive comparison specified by the firm.")
    expect.true(s.var("beats_baseline") == (s.var("candidate_score") > got),
                "Set beats_baseline from the two scores, not by guesswork.")


@check("The test period follows training", id="e3", concept="ml.temporal_leakage")
def split(s):
    expect.true(s.var("test_start_year") > 2025,
                "Set test_start_year after 2025 so the test period is unseen.")


@check("Random work has a fixed seed", id="e4", concept="ml.reproducibility")
def seed(s):
    expect.true(s.var("seed") == 2026,
                "Set seed to 2026 so the model comparison can be rerun.")
