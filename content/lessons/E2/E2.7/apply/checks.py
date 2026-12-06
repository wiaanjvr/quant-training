from qcheck import check, expect

@check("The firm case follows the lesson mechanism", concept="llm.prompt_caching")
def primary(s):
    expect.equal(s.call("response_cache_key", *("model-v1","prompt-p4","source-2026","research",60)), {"key":["model-v1","prompt-p4","source-2026","research"],"ttl_minutes":60,"scope_safe":True,"response_cache_eligible":True}, what="response_cache_key primary result")

@check("The interface is callable", category="quality", concept="llm.prompt_caching")
def interface(s):
    expect.true(callable(s.fn("response_cache_key")), "response_cache_key must be callable")

@check("The same versioned input is deterministic", category="quality", concept="llm.prompt_caching")
def repeat(s):
    expect.equal(s.call("response_cache_key", *("model-v1","prompt-p4","source-2026","research",60)), s.call("response_cache_key", *("model-v1","prompt-p4","source-2026","research",60)), what="repeated run")

@check("Malformed outer input fails clearly", category="edge", concept="llm.prompt_caching")
def malformed(s):
    expect.raises(Exception, s.fn("response_cache_key"), None)

@check("The result is reviewable data rather than model prose", category="quality", concept="llm.prompt_caching")
def reviewable(s):
    expect.true(isinstance(s.call("response_cache_key", *("model-v1","prompt-p4","source-2026","research",60)), dict), "Return a named dictionary contract.")

@check("Boundary case is explicit", category="edge", concept="llm.prompt_caching")
def boundary(s):
    result=s.call("response_cache_key", *("model-v1","prompt-p4","source-2026","research",60))
    expect.true(isinstance(result,dict), "A valid boundary case must remain structured.")

@check("Hidden contract edge", hidden=True, category="edge", concept="llm.prompt_caching", feedback="Preserve strict validation and the named evidence boundary on valid boundary input.")
def hidden_edge(s):
    got=s.call("response_cache_key", *("model-v1","prompt-p4","source-2026","research",60))
    expect.equal(got, {"key":["model-v1","prompt-p4","source-2026","research"],"ttl_minutes":60,"scope_safe":True,"response_cache_eligible":True}, what="hidden contract result")
