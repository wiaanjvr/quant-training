from qcheck import check, expect


@check("A primary setting is named", id="e1", concept="rag.architecture")
def primary(s):
    expect.true(s.var("primary_setting") == "The retrieve-then-generate pipeline", "Set primary_setting to the named rag.architecture concept.")


@check("A secondary setting is named", id="e2", concept="rag.grounding")
def secondary(s):
    expect.true(s.var("secondary_setting") == "Grounding and citations", "Set secondary_setting to the named rag.grounding concept.")


@check("A metric is measured", id="e3", concept="rag.failure_modes")
def metric(s):
    got=s.var("metric_value")
    expect.true(isinstance(got,(int,float)) and abs(got-0.75)<1e-9, "Set metric_value to 0.75.")


@check("The experiment is reproducible", id="e4", concept="rag.architecture")
def seed(s):
    expect.true(s.var("seed") == 2026, "Set seed to 2026.")
