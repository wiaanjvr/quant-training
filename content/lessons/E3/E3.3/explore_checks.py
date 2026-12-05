from qcheck import check, expect


@check("A primary setting is named", id="e1", concept="rag.chunking_strategies")
def primary(s):
    expect.true(s.var("primary_setting") == "Fixed, structural and semantic chunking", "Set primary_setting to the named rag.chunking_strategies concept.")


@check("A secondary setting is named", id="e2", concept="rag.chunk_overlap_context")
def secondary(s):
    expect.true(s.var("secondary_setting") == "Overlap and contextual headers", "Set secondary_setting to the named rag.chunk_overlap_context concept.")


@check("A metric is measured", id="e3", concept="rag.table_chunks")
def metric(s):
    got=s.var("metric_value")
    expect.true(isinstance(got,(int,float)) and abs(got-0.75)<1e-9, "Set metric_value to 0.75.")


@check("The experiment is reproducible", id="e4", concept="rag.chunking_strategies")
def seed(s):
    expect.true(s.var("seed") == 2026, "Set seed to 2026.")
