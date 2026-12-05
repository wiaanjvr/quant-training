from qcheck import check, expect


@check("A primary setting is named", id="e1", concept="rag.context_assembly")
def primary(s):
    expect.true(s.var("primary_setting") == "Assembling context: ordering, deduplication and budgets", "Set primary_setting to the named rag.context_assembly concept.")


@check("A secondary setting is named", id="e2", concept="rag.citation_enforcement")
def secondary(s):
    expect.true(s.var("secondary_setting") == "Forcing answers to cite retrieved passages", "Set secondary_setting to the named rag.citation_enforcement concept.")


@check("A metric is measured", id="e3", concept="rag.abstention")
def metric(s):
    got=s.var("metric_value")
    expect.true(isinstance(got,(int,float)) and abs(got-0.75)<1e-9, "Set metric_value to 0.75.")


@check("The experiment is reproducible", id="e4", concept="rag.context_assembly")
def seed(s):
    expect.true(s.var("seed") == 2026, "Set seed to 2026.")
