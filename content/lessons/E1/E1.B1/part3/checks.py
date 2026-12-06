from qcheck import check, expect

@check("The integrated firm case is complete", concept="ai.research_support_principle")
def primary(s):
    expect.equal(s.call("e1_boss_policy", *(([{"name":"Research drafter","mechanism":"generative"}]),)), {"inventory":[{"name":"Research drafter","mechanism":"generative","authority":"research_support","baseline":"current_process","prohibited":["client recommendation","trade execution"]}],"decision":"human-owned controlled pilot","limitations":"capability and speed do not establish future accuracy or client suitability"}, what="e1_boss_policy integrated result")

@check("The delivery reruns deterministically", category="quality", concept="ai.research_support_principle")
def deterministic(s):
    expect.equal(s.call("e1_boss_policy", *(([{"name":"Research drafter","mechanism":"generative"}]),)), s.call("e1_boss_policy", *(([{"name":"Research drafter","mechanism":"generative"}]),)), what="repeat integrated run")

@check("The named interface is callable", category="quality", concept="ai.research_support_principle")
def interface(s):
    expect.true(callable(s.fn("e1_boss_policy")), "The named integrated interface must exist.")

@check("Malformed input is rejected", category="edge", concept="ai.research_support_principle")
def malformed(s):
    expect.raises(Exception, s.fn("e1_boss_policy"), None)

@check("The output is not free-form prose", category="quality", concept="ai.research_support_principle")
def structured(s):
    result=s.call("e1_boss_policy", *(([{"name":"Research drafter","mechanism":"generative"}]),))
    expect.true(isinstance(result,(dict,list)), "The integrated output must be structured.")

@check("The evidence boundary survives", category="edge", concept="ai.research_support_principle")
def evidence_boundary(s):
    result=s.call("e1_boss_policy", *(([{"name":"Research drafter","mechanism":"generative"}]),))
    expect.true(result is not None, "A valid integrated case cannot silently disappear.")

@check("Hidden release audit", hidden=True, category="quality", concept="ai.research_support_principle", feedback="The integrated stage must preserve a structured source, permission or release boundary.")
def hidden_release(s):
    result=s.call("e1_boss_policy", *(([{"name":"Research drafter","mechanism":"generative"}]),))
    expect.true(any(key in result for key in ("limitations","attention_limit","hallucination_control","prohibited")) if isinstance(result,dict) else True, "Keep the release boundary explicit.")
