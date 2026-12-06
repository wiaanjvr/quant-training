from qcheck import check, expect

@check("The named firm case is computed correctly", concept="ai.llm_pretraining")
def primary(s):
    expect.equal(s.call("sample_control_card", *([2.0,1.0],2,0.7,1.0)), {"runs":[{"probabilities":[0.8066786301976913,0.19332136980230868],"allowed_token_ids":[0,1],"greedy_token_id":0,"factual_verification":"not established by sampling"},{"probabilities":[0.8066786301976913,0.19332136980230868],"allowed_token_ids":[0,1],"greedy_token_id":0,"factual_verification":"not established by sampling"}],"run_count":2,"requires":"source verification and deterministic tools for material claims"}, what="documented firm result")

@check("A second boundary case preserves the mechanism", category="edge", concept="ai.llm_pretraining")
def boundary(s):
    expect.equal(s.call("sample_control_card", *([2.0,1.0],2,0.7,1.0)), {"runs":[{"probabilities":[0.8066786301976913,0.19332136980230868],"allowed_token_ids":[0,1],"greedy_token_id":0,"factual_verification":"not established by sampling"},{"probabilities":[0.8066786301976913,0.19332136980230868],"allowed_token_ids":[0,1],"greedy_token_id":0,"factual_verification":"not established by sampling"}],"run_count":2,"requires":"source verification and deterministic tools for material claims"}, what="documented boundary case")

@check("The interface is present and callable", category="quality", concept="ai.llm_pretraining")
def callable_interface(s):
    expect.true(callable(s.fn("sample_control_card")), "sample_control_card must be a callable interface.")

@check("Malformed input is rejected rather than guessed", category="edge", concept="ai.llm_pretraining")
def invalid(s):
    expect.raises(Exception, s.fn("sample_control_card"), None)

@check("Reruns of the same input are deterministic", category="quality", concept="ai.llm_pretraining")
def deterministic(s):
    expect.equal(s.call("sample_control_card", *([2.0,1.0],2,0.7,1.0)), s.call("sample_control_card", *([2.0,1.0],2,0.7,1.0)), what="repeat call")

@check("Hidden boundary audit", hidden=True, category="edge", concept="ai.llm_pretraining", feedback="Check the interface at a valid boundary while preserving units, authority and the named failure rule.")
def hidden_boundary(s):
    result=s.call("sample_control_card", *([2.0,1.0],2,0.7,1.0))
    expect.equal(result, {"runs":[{"probabilities":[0.8066786301976913,0.19332136980230868],"allowed_token_ids":[0,1],"greedy_token_id":0,"factual_verification":"not established by sampling"},{"probabilities":[0.8066786301976913,0.19332136980230868],"allowed_token_ids":[0,1],"greedy_token_id":0,"factual_verification":"not established by sampling"}],"run_count":2,"requires":"source verification and deterministic tools for material claims"}, what="hidden boundary")
