from qcheck import check, expect

@check("The named firm case is computed correctly", concept="ai.llm_pretraining")
def primary(s):
    expect.equal(s.call("audit_inference_plan", *([2.0,1.0],0.7,0.9,42,True)), {"probabilities":[0.8066786301976913,0.19332136980230868],"allowed_token_ids":[0,1],"greedy_token_id":0,"factual_verification":"not established by sampling","seed":42,"verified":True,"release":True,"limitations":"low temperature and a seed improve reproducibility, not factuality"}, what="documented firm result")

@check("A second boundary case preserves the mechanism", category="edge", concept="ai.llm_pretraining")
def boundary(s):
    expect.equal(s.call("audit_inference_plan", *([2.0,1.0],0.7,0.9,42,True)), {"probabilities":[0.8066786301976913,0.19332136980230868],"allowed_token_ids":[0,1],"greedy_token_id":0,"factual_verification":"not established by sampling","seed":42,"verified":True,"release":True,"limitations":"low temperature and a seed improve reproducibility, not factuality"}, what="documented boundary case")

@check("The interface is present and callable", category="quality", concept="ai.llm_pretraining")
def callable_interface(s):
    expect.true(callable(s.fn("audit_inference_plan")), "audit_inference_plan must be a callable interface.")

@check("Malformed input is rejected rather than guessed", category="edge", concept="ai.llm_pretraining")
def invalid(s):
    expect.raises(Exception, s.fn("audit_inference_plan"), None)

@check("Reruns of the same input are deterministic", category="quality", concept="ai.llm_pretraining")
def deterministic(s):
    expect.equal(s.call("audit_inference_plan", *([2.0,1.0],0.7,0.9,42,True)), s.call("audit_inference_plan", *([2.0,1.0],0.7,0.9,42,True)), what="repeat call")

@check("Hidden boundary audit", hidden=True, category="edge", concept="ai.llm_pretraining", feedback="Check the interface at a valid boundary while preserving units, authority and the named failure rule.")
def hidden_boundary(s):
    result=s.call("audit_inference_plan", *([2.0,1.0],0.7,0.9,42,True))
    expect.equal(result, {"probabilities":[0.8066786301976913,0.19332136980230868],"allowed_token_ids":[0,1],"greedy_token_id":0,"factual_verification":"not established by sampling","seed":42,"verified":True,"release":True,"limitations":"low temperature and a seed improve reproducibility, not factuality"}, what="hidden boundary")

@check("Hidden audit-field check", hidden=True, category="quality", concept="ai.llm_pretraining", feedback="The independent output must keep an explicit evidence or authority limitation, even for valid input.")
def hidden_limitation(s):
    result=s.call("audit_inference_plan", *([2.0,1.0],0.7,0.9,42,True))
    expect.true(isinstance(result, dict), "The result must remain an auditable dictionary.")
    expect.true(any(key in result for key in ("limitations","limitation","stateful_memory","human_owner","explanation")), "Keep the result's interpretation boundary explicit.")
