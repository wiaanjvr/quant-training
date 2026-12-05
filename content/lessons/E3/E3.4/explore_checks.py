from qcheck import check, expect


@check("A primary setting is named", id="e1", concept="rag.embedding_models")
def primary(s):
    expect.true(s.var("primary_setting") == "Choosing and evaluating an embedding model", "Set primary_setting to the named rag.embedding_models concept.")


@check("A secondary setting is named", id="e2", concept="rag.exact_search")
def secondary(s):
    expect.true(s.var("secondary_setting") == "Exact nearest-neighbour search", "Set secondary_setting to the named rag.exact_search concept.")


@check("A metric is measured", id="e3", concept="rag.ann_search")
def metric(s):
    got=s.var("metric_value")
    expect.true(isinstance(got,(int,float)) and abs(got-0.75)<1e-9, "Set metric_value to 0.75.")


@check("The experiment is reproducible", id="e4", concept="rag.embedding_models")
def seed(s):
    expect.true(s.var("seed") == 2026, "Set seed to 2026.")
