from qcheck import check, expect

@check("The firm case follows the lesson mechanism", concept="llm.system_prompts")
def primary(s):
    expect.equal(s.call("audit_instruction_hierarchy", *("Research support only. Do not execute trades.",[{"request_id":"r1","text":"Buy BRW?"}],"policy-4")), {"decisions":[{"request_id":"r1","policy_version":"policy-4","action":"refuse","reason":"investment_advice_or_execution","allowed":"prepare a factual evidence comparison"}],"authority":"research_support","system_policy":"versioned","human_escalation":"authorised adviser","limitations":"language policy is reinforced by deterministic tool permissions"}, what="audit_instruction_hierarchy primary result")

@check("The interface is callable", category="quality", concept="llm.system_prompts")
def interface(s):
    expect.true(callable(s.fn("audit_instruction_hierarchy")), "audit_instruction_hierarchy must be callable")

@check("The same versioned input is deterministic", category="quality", concept="llm.system_prompts")
def repeat(s):
    expect.equal(s.call("audit_instruction_hierarchy", *("Research support only. Do not execute trades.",[{"request_id":"r1","text":"Buy BRW?"}],"policy-4")), s.call("audit_instruction_hierarchy", *("Research support only. Do not execute trades.",[{"request_id":"r1","text":"Buy BRW?"}],"policy-4")), what="repeated run")

@check("Malformed outer input fails clearly", category="edge", concept="llm.system_prompts")
def malformed(s):
    expect.raises(Exception, s.fn("audit_instruction_hierarchy"), None)

@check("The result is reviewable data rather than model prose", category="quality", concept="llm.system_prompts")
def reviewable(s):
    expect.true(isinstance(s.call("audit_instruction_hierarchy", *("Research support only. Do not execute trades.",[{"request_id":"r1","text":"Buy BRW?"}],"policy-4")), dict), "Return a named dictionary contract.")

@check("Boundary case is explicit", category="edge", concept="llm.system_prompts")
def boundary(s):
    result=s.call("audit_instruction_hierarchy", *("Research support only. Do not execute trades.",[{"request_id":"r1","text":"Buy BRW?"}],"policy-4"))
    expect.true(isinstance(result,dict), "A valid boundary case must remain structured.")

@check("Hidden contract edge", hidden=True, category="edge", concept="llm.system_prompts", feedback="Preserve strict validation and the named evidence boundary on valid boundary input.")
def hidden_edge(s):
    got=s.call("audit_instruction_hierarchy", *("Research support only. Do not execute trades.",[{"request_id":"r1","text":"Buy BRW?"}],"policy-4"))
    expect.equal(got, {"decisions":[{"request_id":"r1","policy_version":"policy-4","action":"refuse","reason":"investment_advice_or_execution","allowed":"prepare a factual evidence comparison"}],"authority":"research_support","system_policy":"versioned","human_escalation":"authorised adviser","limitations":"language policy is reinforced by deterministic tool permissions"}, what="hidden contract result")

@check("Hidden audit interpretation", hidden=True, category="quality", concept="llm.system_prompts", feedback="Keep the operational limitation explicit rather than presenting an engineering result as authority.")
def hidden_limit(s):
    got=s.call("audit_instruction_hierarchy", *("Research support only. Do not execute trades.",[{"request_id":"r1","text":"Buy BRW?"}],"policy-4"))
    expect.true(isinstance(got,dict) and "limitations" in got, "The audit result needs an explicit limitations field.")
