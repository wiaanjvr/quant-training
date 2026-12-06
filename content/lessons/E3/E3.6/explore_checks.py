from qcheck import check, expect

@check("Experiment e1 exposes the retrieval control", id="e1", concept="rag.bm25")
def e1(s):
    expect.true(s.var("exact_match") == "BRW-24", "Complete the named experiment and inspect the resulting evidence state.")

@check("Experiment e2 exposes the retrieval control", id="e2", concept="rag.bm25")
def e2(s):
    expect.true(s.var("fused_top") in {"BRW-24", "BRW-23"}, "Complete the named experiment and inspect the resulting evidence state.")

@check("Experiment e3 exposes the retrieval control", id="e3", concept="rag.bm25")
def e3(s):
    expect.true(s.var("rerank_pool_size") == 10, "Complete the named experiment and inspect the resulting evidence state.")

@check("The retrieval audit is replayable", id="e4", concept="rag.bm25")
def e4(s):
    expect.true(set(s.var("audit_fields")) == {"source_id", "version", "entitlement", "as_of"}, "Set audit_fields to the four required request and source dimensions.")
