from qcheck import check, expect

@check("The firm case follows the lesson mechanism", concept="llm.prompt_caching")
def primary(s):
    expect.equal(s.call("prompt_cache_cost", *(2000,6000,2.0,0.4)), {"uncached_usd":24.0,"cached_usd":4.8096,"savings_usd":19.190400000000002,"misses_assumed":1,"currency":"USD"}, what="prompt_cache_cost primary result")

@check("The interface is callable", category="quality", concept="llm.prompt_caching")
def interface(s):
    expect.true(callable(s.fn("prompt_cache_cost")), "prompt_cache_cost must be callable")

@check("The same versioned input is deterministic", category="quality", concept="llm.prompt_caching")
def repeat(s):
    expect.equal(s.call("prompt_cache_cost", *(2000,6000,2.0,0.4)), s.call("prompt_cache_cost", *(2000,6000,2.0,0.4)), what="repeated run")

@check("Malformed outer input fails clearly", category="edge", concept="llm.prompt_caching")
def malformed(s):
    expect.raises(Exception, s.fn("prompt_cache_cost"), None)

@check("The result is reviewable data rather than model prose", category="quality", concept="llm.prompt_caching")
def reviewable(s):
    expect.true(isinstance(s.call("prompt_cache_cost", *(2000,6000,2.0,0.4)), dict), "Return a named dictionary contract.")

@check("Boundary case is explicit", category="edge", concept="llm.prompt_caching")
def boundary(s):
    result=s.call("prompt_cache_cost", *(2000,6000,2.0,0.4))
    expect.true(isinstance(result,dict), "A valid boundary case must remain structured.")

@check("Hidden contract edge", hidden=True, category="edge", concept="llm.prompt_caching", feedback="Preserve strict validation and the named evidence boundary on valid boundary input.")
def hidden_edge(s):
    got=s.call("prompt_cache_cost", *(2000,6000,2.0,0.4))
    expect.equal(got, {"uncached_usd":24.0,"cached_usd":4.8096,"savings_usd":19.190400000000002,"misses_assumed":1,"currency":"USD"}, what="hidden contract result")
