from qcheck import check, expect


@check("A primary setting is named", id="e1", concept="rag.query_rewriting")
def primary(s):
    expect.true(s.var("primary_setting") == "Query rewriting and decomposition", "Set primary_setting to the named rag.query_rewriting concept.")


@check("A secondary setting is named", id="e2", concept="rag.multi_hop")
def secondary(s):
    expect.true(s.var("secondary_setting") == "Multi-hop and iterative retrieval", "Set secondary_setting to the named rag.multi_hop concept.")


@check("A metric is measured", id="e3", concept="rag.temporal_rag")
def metric(s):
    got=s.var("metric_value")
    expect.true(isinstance(got,(int,float)) and abs(got-0.75)<1e-9, "Set metric_value to 0.75.")


@check("The experiment is reproducible", id="e4", concept="rag.query_rewriting")
def seed(s):
    expect.true(s.var("seed") == 2026, "Set seed to 2026.")
