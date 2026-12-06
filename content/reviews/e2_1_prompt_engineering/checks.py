from qcheck import check, expect

@check("The firm case follows the lesson mechanism", concept="llm.prompt_structure")
def primary(s):
    expect.equal(s.call("build_prompt", *("p3","Revenue rose 4%.","Tobias")), {"version":"p3","role":"research drafter","context":"Revenue rose 4%.","audience":"Tobias","task":"summarise material changes","constraints":["use supplied evidence","abstain when absent"],"format":["claim","evidence","source"]}, what="build_prompt primary result")

@check("The interface is callable", category="quality", concept="llm.prompt_structure")
def interface(s):
    expect.true(callable(s.fn("build_prompt")), "build_prompt must be callable")

@check("The same versioned input is deterministic", category="quality", concept="llm.prompt_structure")
def repeat(s):
    expect.equal(s.call("build_prompt", *("p3","Revenue rose 4%.","Tobias")), s.call("build_prompt", *("p3","Revenue rose 4%.","Tobias")), what="repeated run")

@check("Malformed outer input fails clearly", category="edge", concept="llm.prompt_structure")
def malformed(s):
    expect.raises(Exception, s.fn("build_prompt"), None)

@check("The result is reviewable data rather than model prose", category="quality", concept="llm.prompt_structure")
def reviewable(s):
    expect.true(isinstance(s.call("build_prompt", *("p3","Revenue rose 4%.","Tobias")), dict), "Return a named dictionary contract.")

@check("Boundary case is explicit", category="edge", concept="llm.prompt_structure")
def boundary(s):
    result=s.call("build_prompt", *("p3","Revenue rose 4%.","Tobias"))
    expect.true(isinstance(result,dict), "A valid boundary case must remain structured.")

@check("Hidden contract edge", hidden=True, category="edge", concept="llm.prompt_structure", feedback="Preserve strict validation and the named evidence boundary on valid boundary input.")
def hidden_edge(s):
    got=s.call("build_prompt", *("p3","Revenue rose 4%.","Tobias"))
    expect.equal(got, {"version":"p3","role":"research drafter","context":"Revenue rose 4%.","audience":"Tobias","task":"summarise material changes","constraints":["use supplied evidence","abstain when absent"],"format":["claim","evidence","source"]}, what="hidden contract result")
