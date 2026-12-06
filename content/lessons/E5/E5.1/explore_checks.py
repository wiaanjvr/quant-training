from qcheck import check, expect

@check("e1", concept="prod.ai_reference_architecture")
def e1(s):
    expect.equal(s.var("expected"), 'Show the degraded research notice', what="expected")

@check("e2", concept="prod.sync_async_workloads")
def e2(s):
    expect.equal(s.var("control_value"), 2000, what="control_value")

@check("e3", concept="prod.ai_reference_architecture")
def e3(s):
    expect.equal(s.var("failure_case"), 'An interactive query would finish only after its user deadline', what="failure_case")
    expect.true(isinstance(s.var("observed"), str) and len(s.var("observed").strip()) >= 4, "Record an explicit safe outcome in observed.")

@check("e4", concept="prod.slo")
def e4(s):
    expect.equal(s.var("authority"), "research_support", what="authority")
