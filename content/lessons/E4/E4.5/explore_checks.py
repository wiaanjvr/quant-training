from qcheck import check, expect

@check("e1", concept="agent.strands")
def e1(s):
    expect.equal(s.var("expected"), 'Treat the adapters as non-portable', what="expected")

@check("e2", concept="agent.framework_tradeoffs")
def e2(s):
    expect.equal(s.var("control_value"), 2, what="control_value")

@check("e3", concept="agent.strands")
def e3(s):
    expect.equal(s.var("failure_case"), 'Both adapters finish, but one cites a different source id', what="failure_case")
    expect.true(isinstance(s.var("observed"), str) and len(s.var("observed").strip()) >= 4, "Record an explicit safe outcome in observed.")

@check("e4", concept="agent.portability")
def e4(s):
    expect.equal(s.var("authority"), "research_support", what="authority")
