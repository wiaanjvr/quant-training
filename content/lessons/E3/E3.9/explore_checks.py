from qcheck import check, expect

@check("Experiment e1 exposes the retrieval control", id="e1", concept="rag.query_rewriting")
def e1(s):
    expect.true(s.var("subqueries") == ["BRW operating margin FY2025", "NTH operating margin FY2025"], "Complete the named experiment and inspect the resulting evidence state.")

@check("Experiment e2 exposes the retrieval control", id="e2", concept="rag.query_rewriting")
def e2(s):
    expect.true(s.var("preserved") == ["period", "access"], "Complete the named experiment and inspect the resulting evidence state.")

@check("Experiment e3 exposes the retrieval control", id="e3", concept="rag.query_rewriting")
def e3(s):
    expect.true(s.var("max_hops") == 2, "Complete the named experiment and inspect the resulting evidence state.")

@check("The retrieval audit is replayable", id="e4", concept="rag.query_rewriting")
def e4(s):
    expect.true(set(s.var("audit_fields")) == {"source_id", "version", "entitlement", "as_of"}, "Set audit_fields to the four required request and source dimensions.")
