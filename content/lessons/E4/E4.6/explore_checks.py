from qcheck import check, expect

@check("e1", concept="agent.failure_taxonomy")
def e1(s):
    expect.equal(s.var("expected"), 'Escalate or reconcile instead of replaying', what="expected")

@check("e2", concept="agent.retries_timeouts")
def e2(s):
    expect.equal(s.var("control_value"), 3, what="control_value")

@check("e3", concept="agent.failure_taxonomy")
def e3(s):
    expect.equal(s.var("failure_case"), 'A write call times out and has no idempotency key', what="failure_case")
    expect.true(isinstance(s.var("observed"), str) and len(s.var("observed").strip()) >= 4, "Record an explicit safe outcome in observed.")

@check("e4", concept="agent.graceful_degradation")
def e4(s):
    expect.equal(s.var("authority"), "research_support", what="authority")
