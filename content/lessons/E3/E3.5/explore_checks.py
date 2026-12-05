from qcheck import check, expect


@check("A primary setting is named", id="e1", concept="rag.vector_stores")
def primary(s):
    expect.true(s.var("primary_setting") == "Vector stores and metadata filtering", "Set primary_setting to the named rag.vector_stores concept.")


@check("A secondary setting is named", id="e2", concept="rag.index_lifecycle")
def secondary(s):
    expect.true(s.var("secondary_setting") == "Index updates, deletes and versioning", "Set secondary_setting to the named rag.index_lifecycle concept.")


@check("A metric is measured", id="e3", concept="rag.access_filtering")
def metric(s):
    got=s.var("metric_value")
    expect.true(isinstance(got,(int,float)) and abs(got-0.75)<1e-9, "Set metric_value to 0.75.")


@check("The experiment is reproducible", id="e4", concept="rag.vector_stores")
def seed(s):
    expect.true(s.var("seed") == 2026, "Set seed to 2026.")
