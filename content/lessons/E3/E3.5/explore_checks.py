from qcheck import check, expect

@check("Experiment e1 exposes the retrieval control", id="e1", concept="rag.vector_stores")
def e1(s):
    expect.true(s.var("safe_top") == "P1", "Complete the named experiment and inspect the resulting evidence state.")

@check("Experiment e2 exposes the retrieval control", id="e2", concept="rag.vector_stores")
def e2(s):
    expect.true(s.var("index_version") == "index-7", "Complete the named experiment and inspect the resulting evidence state.")

@check("Experiment e3 exposes the retrieval control", id="e3", concept="rag.vector_stores")
def e3(s):
    expect.true(s.var("delete_verified") is True, "Complete the named experiment and inspect the resulting evidence state.")

@check("The retrieval audit is replayable", id="e4", concept="rag.vector_stores")
def e4(s):
    expect.true(set(s.var("audit_fields")) == {"source_id", "version", "entitlement", "as_of"}, "Set audit_fields to the four required request and source dimensions.")
