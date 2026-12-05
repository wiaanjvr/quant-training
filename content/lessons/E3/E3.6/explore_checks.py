from qcheck import check, expect


@check("A primary setting is named", id="e1", concept="rag.bm25")
def primary(s):
    expect.true(s.var("primary_setting") == "Lexical search with BM25", "Set primary_setting to the named rag.bm25 concept.")


@check("A secondary setting is named", id="e2", concept="rag.hybrid_fusion")
def secondary(s):
    expect.true(s.var("secondary_setting") == "Hybrid retrieval and rank fusion", "Set secondary_setting to the named rag.hybrid_fusion concept.")


@check("A metric is measured", id="e3", concept="rag.reranking")
def metric(s):
    got=s.var("metric_value")
    expect.true(isinstance(got,(int,float)) and abs(got-0.75)<1e-9, "Set metric_value to 0.75.")


@check("The experiment is reproducible", id="e4", concept="rag.bm25")
def seed(s):
    expect.true(s.var("seed") == 2026, "Set seed to 2026.")
