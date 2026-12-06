from qcheck import check, expect

@check("The firm case follows the lesson mechanism", concept="llm.prompt_structure")
def primary(s):
    expect.equal(s.call("render_release_prompts", *([{"release_id":"BRW-Q4","version":"p3","source":"Revenue rose 4%."}],"Tobias")), {"prompts":[{"release_id":"BRW-Q4","prompt":{"version":"p3","role":"research drafter","context":"Revenue rose 4%.","audience":"Tobias","task":"summarise material changes","constraints":["use supplied evidence","abstain when absent"],"format":["claim","evidence","source"]}}],"baseline_version":"current_house_prompt","evaluation":"fixed held-out releases"}, what="render_release_prompts primary result")

@check("The interface is callable", category="quality", concept="llm.prompt_structure")
def interface(s):
    expect.true(callable(s.fn("render_release_prompts")), "render_release_prompts must be callable")

@check("The same versioned input is deterministic", category="quality", concept="llm.prompt_structure")
def repeat(s):
    expect.equal(s.call("render_release_prompts", *([{"release_id":"BRW-Q4","version":"p3","source":"Revenue rose 4%."}],"Tobias")), s.call("render_release_prompts", *([{"release_id":"BRW-Q4","version":"p3","source":"Revenue rose 4%."}],"Tobias")), what="repeated run")

@check("Malformed outer input fails clearly", category="edge", concept="llm.prompt_structure")
def malformed(s):
    expect.raises(Exception, s.fn("render_release_prompts"), None)

@check("The result is reviewable data rather than model prose", category="quality", concept="llm.prompt_structure")
def reviewable(s):
    expect.true(isinstance(s.call("render_release_prompts", *([{"release_id":"BRW-Q4","version":"p3","source":"Revenue rose 4%."}],"Tobias")), dict), "Return a named dictionary contract.")

@check("Boundary case is explicit", category="edge", concept="llm.prompt_structure")
def boundary(s):
    result=s.call("render_release_prompts", *([{"release_id":"BRW-Q4","version":"p3","source":"Revenue rose 4%."}],"Tobias"))
    expect.true(isinstance(result,dict), "A valid boundary case must remain structured.")

@check("Hidden contract edge", hidden=True, category="edge", concept="llm.prompt_structure", feedback="Preserve strict validation and the named evidence boundary on valid boundary input.")
def hidden_edge(s):
    got=s.call("render_release_prompts", *([{"release_id":"BRW-Q4","version":"p3","source":"Revenue rose 4%."}],"Tobias"))
    expect.equal(got, {"prompts":[{"release_id":"BRW-Q4","prompt":{"version":"p3","role":"research drafter","context":"Revenue rose 4%.","audience":"Tobias","task":"summarise material changes","constraints":["use supplied evidence","abstain when absent"],"format":["claim","evidence","source"]}}],"baseline_version":"current_house_prompt","evaluation":"fixed held-out releases"}, what="hidden contract result")
