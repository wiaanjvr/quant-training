from qcheck import check, expect

@check("e1", concept="prod.cost_attribution")
def e1(s):
    expect.equal(s.var("expected"), 'Compare cost per accepted output, not API spend', what="expected")

@check("e2", concept="prod.cost_levers")
def e2(s):
    expect.equal(s.var("control_value"), 1.5, what="control_value")

@check("e3", concept="prod.cost_attribution")
def e3(s):
    expect.equal(s.var("failure_case"), 'A cheaper route produces half as many analyst-accepted reports', what="failure_case")
    expect.true(isinstance(s.var("observed"), str) and len(s.var("observed").strip()) >= 4, "Record an explicit safe outcome in observed.")

@check("e4", concept="prod.unit_economics")
def e4(s):
    expect.equal(s.var("authority"), "research_support", what="authority")
