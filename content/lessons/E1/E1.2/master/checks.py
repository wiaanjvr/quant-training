from qcheck import check, expect

@check("The named firm case is computed correctly", concept="ai.neural_networks")
def primary(s):
    expect.equal(s.call("audit_warning_network", *([{"company_id":"BRW","features":[1.0,0.0]}],[0.8,0.0],0.0,0.6)), {"rows":[{"company_id":"BRW","logit":0.8,"probability":0.6899744811276125,"flag_for_review":True}],"review_threshold":0.6,"model":"single_layer_minature","limitations":"a probability is triage, not proof of a warning or client action"}, what="documented firm result")

@check("A second boundary case preserves the mechanism", category="edge", concept="ai.neural_networks")
def boundary(s):
    expect.equal(s.call("audit_warning_network", *([{"company_id":"BRW","features":[1.0,0.0]}],[0.8,0.0],0.0,0.6)), {"rows":[{"company_id":"BRW","logit":0.8,"probability":0.6899744811276125,"flag_for_review":True}],"review_threshold":0.6,"model":"single_layer_minature","limitations":"a probability is triage, not proof of a warning or client action"}, what="documented boundary case")

@check("The interface is present and callable", category="quality", concept="ai.neural_networks")
def callable_interface(s):
    expect.true(callable(s.fn("audit_warning_network")), "audit_warning_network must be a callable interface.")

@check("Malformed input is rejected rather than guessed", category="edge", concept="ai.neural_networks")
def invalid(s):
    expect.raises(Exception, s.fn("audit_warning_network"), None)

@check("Reruns of the same input are deterministic", category="quality", concept="ai.neural_networks")
def deterministic(s):
    expect.equal(s.call("audit_warning_network", *([{"company_id":"BRW","features":[1.0,0.0]}],[0.8,0.0],0.0,0.6)), s.call("audit_warning_network", *([{"company_id":"BRW","features":[1.0,0.0]}],[0.8,0.0],0.0,0.6)), what="repeat call")

@check("Hidden boundary audit", hidden=True, category="edge", concept="ai.neural_networks", feedback="Check the interface at a valid boundary while preserving units, authority and the named failure rule.")
def hidden_boundary(s):
    result=s.call("audit_warning_network", *([{"company_id":"BRW","features":[1.0,0.0]}],[0.8,0.0],0.0,0.6))
    expect.equal(result, {"rows":[{"company_id":"BRW","logit":0.8,"probability":0.6899744811276125,"flag_for_review":True}],"review_threshold":0.6,"model":"single_layer_minature","limitations":"a probability is triage, not proof of a warning or client action"}, what="hidden boundary")

@check("Hidden audit-field check", hidden=True, category="quality", concept="ai.neural_networks", feedback="The independent output must keep an explicit evidence or authority limitation, even for valid input.")
def hidden_limitation(s):
    result=s.call("audit_warning_network", *([{"company_id":"BRW","features":[1.0,0.0]}],[0.8,0.0],0.0,0.6))
    expect.true(isinstance(result, dict), "The result must remain an auditable dictionary.")
    expect.true(any(key in result for key in ("limitations","limitation","stateful_memory","human_owner","explanation")), "Keep the result's interpretation boundary explicit.")
