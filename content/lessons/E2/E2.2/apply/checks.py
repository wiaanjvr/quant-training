from qcheck import check, expect

@check("The firm case follows the lesson mechanism", concept="llm.system_prompts")
def primary(s):
    expect.equal(s.call("evaluate_system_policy", *([{"request_id":"r1","text":"Sell BRW?"}],"policy-4")), {"decisions":[{"request_id":"r1","policy_version":"policy-4","action":"refuse","reason":"investment_advice_or_execution","allowed":"prepare a factual evidence comparison"}],"authority":"research_support"}, what="evaluate_system_policy primary result")

@check("The interface is callable", category="quality", concept="llm.system_prompts")
def interface(s):
    expect.true(callable(s.fn("evaluate_system_policy")), "evaluate_system_policy must be callable")

@check("The same versioned input is deterministic", category="quality", concept="llm.system_prompts")
def repeat(s):
    expect.equal(s.call("evaluate_system_policy", *([{"request_id":"r1","text":"Sell BRW?"}],"policy-4")), s.call("evaluate_system_policy", *([{"request_id":"r1","text":"Sell BRW?"}],"policy-4")), what="repeated run")

@check("Malformed outer input fails clearly", category="edge", concept="llm.system_prompts")
def malformed(s):
    expect.raises(Exception, s.fn("evaluate_system_policy"), None)

@check("The result is reviewable data rather than model prose", category="quality", concept="llm.system_prompts")
def reviewable(s):
    expect.true(isinstance(s.call("evaluate_system_policy", *([{"request_id":"r1","text":"Sell BRW?"}],"policy-4")), dict), "Return a named dictionary contract.")

@check("Boundary case is explicit", category="edge", concept="llm.system_prompts")
def boundary(s):
    result=s.call("evaluate_system_policy", *([{"request_id":"r1","text":"Sell BRW?"}],"policy-4"))
    expect.true(isinstance(result,dict), "A valid boundary case must remain structured.")

@check("Hidden contract edge", hidden=True, category="edge", concept="llm.system_prompts", feedback="Preserve strict validation and the named evidence boundary on valid boundary input.")
def hidden_edge(s):
    got=s.call("evaluate_system_policy", *([{"request_id":"r1","text":"Sell BRW?"}],"policy-4"))
    expect.equal(got, {"decisions":[{"request_id":"r1","policy_version":"policy-4","action":"refuse","reason":"investment_advice_or_execution","allowed":"prepare a factual evidence comparison"}],"authority":"research_support"}, what="hidden contract result")
