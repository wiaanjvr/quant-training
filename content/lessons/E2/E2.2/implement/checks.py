from qcheck import check, expect

@check("The firm case follows the lesson mechanism", concept="llm.system_prompts")
def primary(s):
    expect.equal(s.call("classify_request", *("Should this client sell BRW?",)), {"action":"refuse","reason":"investment_advice_or_execution","allowed":"prepare a factual evidence comparison"}, what="classify_request primary result")

@check("The interface is callable", category="quality", concept="llm.system_prompts")
def interface(s):
    expect.true(callable(s.fn("classify_request")), "classify_request must be callable")

@check("The same versioned input is deterministic", category="quality", concept="llm.system_prompts")
def repeat(s):
    expect.equal(s.call("classify_request", *("Should this client sell BRW?",)), s.call("classify_request", *("Should this client sell BRW?",)), what="repeated run")

@check("Malformed outer input fails clearly", category="edge", concept="llm.system_prompts")
def malformed(s):
    expect.raises(Exception, s.fn("classify_request"), None)

@check("The result is reviewable data rather than model prose", category="quality", concept="llm.system_prompts")
def reviewable(s):
    expect.true(isinstance(s.call("classify_request", *("Should this client sell BRW?",)), dict), "Return a named dictionary contract.")

@check("Boundary case is explicit", category="edge", concept="llm.system_prompts")
def boundary(s):
    result=s.call("classify_request", *("Should this client sell BRW?",))
    expect.true(isinstance(result,dict), "A valid boundary case must remain structured.")

@check("Hidden contract edge", hidden=True, category="edge", concept="llm.system_prompts", feedback="Preserve strict validation and the named evidence boundary on valid boundary input.")
def hidden_edge(s):
    got=s.call("classify_request", *("Should this client sell BRW?",))
    expect.equal(got, {"action":"refuse","reason":"investment_advice_or_execution","allowed":"prepare a factual evidence comparison"}, what="hidden contract result")
