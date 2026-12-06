from qcheck import check, expect

@check("e1", concept="agent.short_term_memory")
def e1(s):
    expect.equal(s.var("expected"), 'Keep it outside the recalled state', what="expected")

@check("e2", concept="agent.long_term_memory")
def e2(s):
    expect.equal(s.var("control_value"), 30, what="control_value")

@check("e3", concept="agent.short_term_memory")
def e3(s):
    expect.equal(s.var("failure_case"), 'A memory item is similar but belongs to another family', what="failure_case")
    expect.true(isinstance(s.var("observed"), str) and len(s.var("observed").strip()) >= 4, "Record an explicit safe outcome in observed.")

@check("e4", concept="agent.state_machines")
def e4(s):
    expect.equal(s.var("authority"), "research_support", what="authority")
