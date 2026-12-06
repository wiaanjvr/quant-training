from qcheck import check, expect

@check("The firm case follows the lesson mechanism", concept="llm.prompt_caching")
def primary(s):
    expect.equal(s.call("cache_release_plan", *(2000,6000,{"model":"m1","prompt":"p4","source":"s9"},"research",60)), {"uncached_usd":24.0,"cached_usd":4.8096,"savings_usd":19.190400000000002,"misses_assumed":1,"currency":"USD","key":["m1","p4","s9","research"],"ttl_minutes":60,"scope_safe":True,"response_cache_eligible":True,"release":True,"limitations":"cache savings do not include changing input, output tokens, misses or stale invalidation risk"}, what="cache_release_plan primary result")

@check("The interface is callable", category="quality", concept="llm.prompt_caching")
def interface(s):
    expect.true(callable(s.fn("cache_release_plan")), "cache_release_plan must be callable")

@check("The same versioned input is deterministic", category="quality", concept="llm.prompt_caching")
def repeat(s):
    expect.equal(s.call("cache_release_plan", *(2000,6000,{"model":"m1","prompt":"p4","source":"s9"},"research",60)), s.call("cache_release_plan", *(2000,6000,{"model":"m1","prompt":"p4","source":"s9"},"research",60)), what="repeated run")

@check("Malformed outer input fails clearly", category="edge", concept="llm.prompt_caching")
def malformed(s):
    expect.raises(Exception, s.fn("cache_release_plan"), None)

@check("The result is reviewable data rather than model prose", category="quality", concept="llm.prompt_caching")
def reviewable(s):
    expect.true(isinstance(s.call("cache_release_plan", *(2000,6000,{"model":"m1","prompt":"p4","source":"s9"},"research",60)), dict), "Return a named dictionary contract.")

@check("Boundary case is explicit", category="edge", concept="llm.prompt_caching")
def boundary(s):
    result=s.call("cache_release_plan", *(2000,6000,{"model":"m1","prompt":"p4","source":"s9"},"research",60))
    expect.true(isinstance(result,dict), "A valid boundary case must remain structured.")

@check("Hidden contract edge", hidden=True, category="edge", concept="llm.prompt_caching", feedback="Preserve strict validation and the named evidence boundary on valid boundary input.")
def hidden_edge(s):
    got=s.call("cache_release_plan", *(2000,6000,{"model":"m1","prompt":"p4","source":"s9"},"research",60))
    expect.equal(got, {"uncached_usd":24.0,"cached_usd":4.8096,"savings_usd":19.190400000000002,"misses_assumed":1,"currency":"USD","key":["m1","p4","s9","research"],"ttl_minutes":60,"scope_safe":True,"response_cache_eligible":True,"release":True,"limitations":"cache savings do not include changing input, output tokens, misses or stale invalidation risk"}, what="hidden contract result")

@check("Hidden audit interpretation", hidden=True, category="quality", concept="llm.prompt_caching", feedback="Keep the operational limitation explicit rather than presenting an engineering result as authority.")
def hidden_limit(s):
    got=s.call("cache_release_plan", *(2000,6000,{"model":"m1","prompt":"p4","source":"s9"},"research",60))
    expect.true(isinstance(got,dict) and "limitations" in got, "The audit result needs an explicit limitations field.")
