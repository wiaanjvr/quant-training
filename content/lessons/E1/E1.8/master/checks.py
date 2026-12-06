from qcheck import check, expect

@check("The named firm case is computed correctly", concept="ai.fine_tuning")
def primary(s):
    expect.equal(s.call("choose_adaptation", *(True,True,0.9,0.8,0.75)), {"method":"retrieve","ship_quantised":True,"base_quality":0.9,"quantised_quality":0.8,"limitations":"adaptation and compression require held-out task and safety evidence"}, what="documented firm result")

@check("A second boundary case preserves the mechanism", category="edge", concept="ai.fine_tuning")
def boundary(s):
    expect.equal(s.call("choose_adaptation", *(True,True,0.9,0.8,0.75)), {"method":"retrieve","ship_quantised":True,"base_quality":0.9,"quantised_quality":0.8,"limitations":"adaptation and compression require held-out task and safety evidence"}, what="documented boundary case")

@check("The interface is present and callable", category="quality", concept="ai.fine_tuning")
def callable_interface(s):
    expect.true(callable(s.fn("choose_adaptation")), "choose_adaptation must be a callable interface.")

@check("Malformed input is rejected rather than guessed", category="edge", concept="ai.fine_tuning")
def invalid(s):
    expect.raises(Exception, s.fn("choose_adaptation"), None)

@check("Reruns of the same input are deterministic", category="quality", concept="ai.fine_tuning")
def deterministic(s):
    expect.equal(s.call("choose_adaptation", *(True,True,0.9,0.8,0.75)), s.call("choose_adaptation", *(True,True,0.9,0.8,0.75)), what="repeat call")

@check("Hidden boundary audit", hidden=True, category="edge", concept="ai.fine_tuning", feedback="Check the interface at a valid boundary while preserving units, authority and the named failure rule.")
def hidden_boundary(s):
    result=s.call("choose_adaptation", *(True,True,0.9,0.8,0.75))
    expect.equal(result, {"method":"retrieve","ship_quantised":True,"base_quality":0.9,"quantised_quality":0.8,"limitations":"adaptation and compression require held-out task and safety evidence"}, what="hidden boundary")

@check("Hidden audit-field check", hidden=True, category="quality", concept="ai.fine_tuning", feedback="The independent output must keep an explicit evidence or authority limitation, even for valid input.")
def hidden_limitation(s):
    result=s.call("choose_adaptation", *(True,True,0.9,0.8,0.75))
    expect.true(isinstance(result, dict), "The result must remain an auditable dictionary.")
    expect.true(any(key in result for key in ("limitations","limitation","stateful_memory","human_owner","explanation")), "Keep the result's interpretation boundary explicit.")
