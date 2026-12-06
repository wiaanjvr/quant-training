from qcheck import check, expect

@check("Experiment e1 exposes the retrieval control", id="e1", concept="rag.chunking_strategies")
def e1(s):
    expect.true("2025 GBPm" in s.var("table_chunk") and "2024 GBPm" in s.var("table_chunk") and "Revenue" in s.var("table_chunk"), "Complete the named experiment and inspect the resulting evidence state.")

@check("Experiment e2 exposes the retrieval control", id="e2", concept="rag.chunking_strategies")
def e2(s):
    expect.true(s.var("overlap") == 2, "Complete the named experiment and inspect the resulting evidence state.")

@check("Experiment e3 exposes the retrieval control", id="e3", concept="rag.chunking_strategies")
def e3(s):
    expect.true(s.var("source_anchor") == "report_42:p3", "Complete the named experiment and inspect the resulting evidence state.")

@check("The retrieval audit is replayable", id="e4", concept="rag.chunking_strategies")
def e4(s):
    expect.true(set(s.var("audit_fields")) == {"source_id", "version", "entitlement", "as_of"}, "Set audit_fields to the four required request and source dimensions.")
