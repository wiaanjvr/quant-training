from qcheck import check, expect

@check("The named firm case is computed correctly", concept="ai.llm_pretraining")
def primary(s):
    expect.equal(s.call("next_token_distribution", *([2.0,1.0,0.0],1.0,0.8)), {"probabilities":[0.6652409557748218,0.24472847105479764,0.09003057317038046],"allowed_token_ids":[0,1],"greedy_token_id":0,"factual_verification":"not established by sampling"}, what="documented firm result")

@check("A second boundary case preserves the mechanism", category="edge", concept="ai.llm_pretraining")
def boundary(s):
    expect.equal(s.call("next_token_distribution", *([0.0,0.0],2.0,0.9)), {"probabilities":[0.5,0.5],"allowed_token_ids":[0,1],"greedy_token_id":0,"factual_verification":"not established by sampling"}, what="documented boundary case")

@check("The interface is present and callable", category="quality", concept="ai.llm_pretraining")
def callable_interface(s):
    expect.true(callable(s.fn("next_token_distribution")), "next_token_distribution must be a callable interface.")

@check("Malformed input is rejected rather than guessed", category="edge", concept="ai.llm_pretraining")
def invalid(s):
    expect.raises(Exception, s.fn("next_token_distribution"), None)

@check("Reruns of the same input are deterministic", category="quality", concept="ai.llm_pretraining")
def deterministic(s):
    expect.equal(s.call("next_token_distribution", *([2.0,1.0,0.0],1.0,0.8)), s.call("next_token_distribution", *([2.0,1.0,0.0],1.0,0.8)), what="repeat call")

@check("Hidden boundary audit", hidden=True, category="edge", concept="ai.llm_pretraining", feedback="Check the interface at a valid boundary while preserving units, authority and the named failure rule.")
def hidden_boundary(s):
    result=s.call("next_token_distribution", *([0.0,0.0],2.0,0.9))
    expect.equal(result, {"probabilities":[0.5,0.5],"allowed_token_ids":[0,1],"greedy_token_id":0,"factual_verification":"not established by sampling"}, what="hidden boundary")
