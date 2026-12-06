from qcheck import check, expect

@check("e1", concept="prod.llm_tracing")
def e1(s):
    expect.equal(s.var("expected"), 'Reject the broken trace graph', what="expected")

@check("e2", concept="prod.ai_metrics")
def e2(s):
    expect.equal(s.var("control_value"), 30, what="control_value")

@check("e3", concept="prod.llm_tracing")
def e3(s):
    expect.equal(s.var("failure_case"), 'A child span names a parent absent from the trace', what="failure_case")
    expect.true(isinstance(s.var("observed"), str) and len(s.var("observed").strip()) >= 4, "Record an explicit safe outcome in observed.")

@check("e4", concept="prod.trace_privacy")
def e4(s):
    expect.equal(s.var("authority"), "research_support", what="authority")
