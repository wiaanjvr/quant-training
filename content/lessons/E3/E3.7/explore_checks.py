from qcheck import check, expect

@check("Experiment e1 exposes the retrieval control", id="e1", concept="rag.retrieval_metrics")
def e1(s):
    expect.true(abs(float(s.var("recall_1")) - 0.5) < 1e-12, "Complete the named experiment and inspect the resulting evidence state.")

@check("Experiment e2 exposes the retrieval control", id="e2", concept="rag.retrieval_metrics")
def e2(s):
    expect.true(float(s.var("mrr")) == 1.0, "Complete the named experiment and inspect the resulting evidence state.")

@check("Experiment e3 exposes the retrieval control", id="e3", concept="rag.retrieval_metrics")
def e3(s):
    expect.true({"question", "relevant_ids", "expected_facts", "slice"} <= set(s.var("golden_fields")), "Complete the named experiment and inspect the resulting evidence state.")

@check("The retrieval audit is replayable", id="e4", concept="rag.retrieval_metrics")
def e4(s):
    expect.true(set(s.var("audit_fields")) == {"source_id", "version", "entitlement", "as_of"}, "Set audit_fields to the four required request and source dimensions.")
