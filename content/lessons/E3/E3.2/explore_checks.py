from qcheck import check, expect

@check("Experiment e1 exposes the retrieval control", id="e1", concept="rag.parsing")
def e1(s):
    expect.true(len(s.var("unique_manifest")) == 1, "Complete the named experiment and inspect the resulting evidence state.")

@check("Experiment e2 exposes the retrieval control", id="e2", concept="rag.parsing")
def e2(s):
    expect.true({"path", "source_date", "company_id", "access_level"} <= set(s.var("required_metadata")), "Complete the named experiment and inspect the resulting evidence state.")

@check("Experiment e3 exposes the retrieval control", id="e3", concept="rag.parsing")
def e3(s):
    expect.true(s.var("parser_status") == "quarantine", "Complete the named experiment and inspect the resulting evidence state.")

@check("The retrieval audit is replayable", id="e4", concept="rag.parsing")
def e4(s):
    expect.true(set(s.var("audit_fields")) == {"source_id", "version", "entitlement", "as_of"}, "Set audit_fields to the four required request and source dimensions.")
