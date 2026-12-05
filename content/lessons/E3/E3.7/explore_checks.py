from qcheck import check, expect


@check("A primary setting is named", id="e1", concept="rag.retrieval_metrics")
def primary(s):
    expect.true(s.var("primary_setting") == "Recall at k, MRR and nDCG", "Set primary_setting to the named rag.retrieval_metrics concept.")


@check("A secondary setting is named", id="e2", concept="rag.golden_sets")
def secondary(s):
    expect.true(s.var("secondary_setting") == "Building a golden question set", "Set secondary_setting to the named rag.golden_sets concept.")


@check("A metric is measured", id="e3", concept="rag.end_to_end_eval")
def metric(s):
    got=s.var("metric_value")
    expect.true(isinstance(got,(int,float)) and abs(got-0.75)<1e-9, "Set metric_value to 0.75.")


@check("The experiment is reproducible", id="e4", concept="rag.retrieval_metrics")
def seed(s):
    expect.true(s.var("seed") == 2026, "Set seed to 2026.")
