from qcheck import check, expect

@check("e1", concept="ai.statement_extraction")
def e1(s):
    expect.equal(s.var("expected"), 'Do not calculate an operating margin', what="expected")

@check("e2", concept="ai.accounting_validation")
def e2(s):
    expect.equal(s.var("control_value"), 0.01, what="control_value")

@check("e3", concept="ai.statement_extraction")
def e3(s):
    expect.equal(s.var("failure_case"), 'Revenue is zero but operating profit is populated', what="failure_case")
    expect.true(isinstance(s.var("observed"), str) and len(s.var("observed").strip()) >= 4, "Record an explicit safe outcome in observed.")

@check("e4", concept="ai.extraction_review")
def e4(s):
    expect.equal(s.var("authority"), "research_support", what="authority")
