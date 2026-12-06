from qcheck import check, expect

@check("Experiment e1 exposes the retrieval control", id="e1", concept="rag.architecture")
def e1(s):
    expect.true(s.var("answer_source") == "N19", "Complete the named experiment and inspect the resulting evidence state.")

@check("Experiment e2 exposes the retrieval control", id="e2", concept="rag.architecture")
def e2(s):
    expect.true(s.var("current_view") == "N21", "Complete the named experiment and inspect the resulting evidence state.")

@check("Experiment e3 exposes the retrieval control", id="e3", concept="rag.architecture")
def e3(s):
    expect.true(s.var("abstain") is True, "Complete the named experiment and inspect the resulting evidence state.")

@check("The retrieval audit is replayable", id="e4", concept="rag.architecture")
def e4(s):
    expect.true(set(s.var("audit_fields")) == {"source_id", "version", "entitlement", "as_of"}, "Set audit_fields to the four required request and source dimensions.")
