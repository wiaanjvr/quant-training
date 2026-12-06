from qcheck import check, expect

@check("Experiment e1 exposes the retrieval control", id="e1", concept="rag.embedding_models")
def e1(s):
    expect.true(s.var("exact_top") == "A", "Complete the named experiment and inspect the resulting evidence state.")

@check("Experiment e2 exposes the retrieval control", id="e2", concept="rag.embedding_models")
def e2(s):
    expect.true(s.var("ann_recall_at_5") == 0.92, "Complete the named experiment and inspect the resulting evidence state.")

@check("Experiment e3 exposes the retrieval control", id="e3", concept="rag.embedding_models")
def e3(s):
    expect.true(s.var("version_pair") == ("embed-v3", "index-v1"), "Complete the named experiment and inspect the resulting evidence state.")

@check("The retrieval audit is replayable", id="e4", concept="rag.embedding_models")
def e4(s):
    expect.true(set(s.var("audit_fields")) == {"source_id", "version", "entitlement", "as_of"}, "Set audit_fields to the four required request and source dimensions.")
