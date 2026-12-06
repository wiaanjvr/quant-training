from qcheck import check, expect

@check("The named firm case is computed correctly", concept="ai.neural_networks")
def primary(s):
    expect.equal(s.call("score_profit_warnings", *([{"company_id":"BRW","features":[1.0,0.0]}],[0.8,0.0],0.0)), {"rows":[{"company_id":"BRW","logit":0.8,"probability":0.6899744811276125,"flag_for_review":False}],"baseline":"human review queue"}, what="documented firm result")

@check("A second boundary case preserves the mechanism", category="edge", concept="ai.neural_networks")
def boundary(s):
    expect.equal(s.call("score_profit_warnings", *([{"company_id":"BRW","features":[1.0,0.0]}],[0.8,0.0],0.0)), {"rows":[{"company_id":"BRW","logit":0.8,"probability":0.6899744811276125,"flag_for_review":False}],"baseline":"human review queue"}, what="documented boundary case")

@check("The interface is present and callable", category="quality", concept="ai.neural_networks")
def callable_interface(s):
    expect.true(callable(s.fn("score_profit_warnings")), "score_profit_warnings must be a callable interface.")

@check("Malformed input is rejected rather than guessed", category="edge", concept="ai.neural_networks")
def invalid(s):
    expect.raises(Exception, s.fn("score_profit_warnings"), None)

@check("Reruns of the same input are deterministic", category="quality", concept="ai.neural_networks")
def deterministic(s):
    expect.equal(s.call("score_profit_warnings", *([{"company_id":"BRW","features":[1.0,0.0]}],[0.8,0.0],0.0)), s.call("score_profit_warnings", *([{"company_id":"BRW","features":[1.0,0.0]}],[0.8,0.0],0.0)), what="repeat call")

@check("Hidden boundary audit", hidden=True, category="edge", concept="ai.neural_networks", feedback="Check the interface at a valid boundary while preserving units, authority and the named failure rule.")
def hidden_boundary(s):
    result=s.call("score_profit_warnings", *([{"company_id":"BRW","features":[1.0,0.0]}],[0.8,0.0],0.0))
    expect.equal(result, {"rows":[{"company_id":"BRW","logit":0.8,"probability":0.6899744811276125,"flag_for_review":False}],"baseline":"human review queue"}, what="hidden boundary")
