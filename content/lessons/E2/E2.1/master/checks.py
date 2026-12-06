from qcheck import check, expect

@check("The firm case follows the lesson mechanism", concept="llm.prompt_structure")
def primary(s):
    expect.equal(s.call("compare_prompt_versions", *({"version":"p3","role":"r","context":"c","task":"t","constraints":[],"format":[]} ,{"version":"p2","role":"r","context":"c","task":"t","constraints":[],"format":[]},10)), {"valid_contract":True,"held_out_count":10,"candidate_version":"p3","baseline_version":"p2","promotion":True,"limitations":"one prompt change is evidence only on the declared held-out task"}, what="compare_prompt_versions primary result")

@check("The interface is callable", category="quality", concept="llm.prompt_structure")
def interface(s):
    expect.true(callable(s.fn("compare_prompt_versions")), "compare_prompt_versions must be callable")

@check("The same versioned input is deterministic", category="quality", concept="llm.prompt_structure")
def repeat(s):
    expect.equal(s.call("compare_prompt_versions", *({"version":"p3","role":"r","context":"c","task":"t","constraints":[],"format":[]} ,{"version":"p2","role":"r","context":"c","task":"t","constraints":[],"format":[]},10)), s.call("compare_prompt_versions", *({"version":"p3","role":"r","context":"c","task":"t","constraints":[],"format":[]} ,{"version":"p2","role":"r","context":"c","task":"t","constraints":[],"format":[]},10)), what="repeated run")

@check("Malformed outer input fails clearly", category="edge", concept="llm.prompt_structure")
def malformed(s):
    expect.raises(Exception, s.fn("compare_prompt_versions"), None)

@check("The result is reviewable data rather than model prose", category="quality", concept="llm.prompt_structure")
def reviewable(s):
    expect.true(isinstance(s.call("compare_prompt_versions", *({"version":"p3","role":"r","context":"c","task":"t","constraints":[],"format":[]} ,{"version":"p2","role":"r","context":"c","task":"t","constraints":[],"format":[]},10)), dict), "Return a named dictionary contract.")

@check("Boundary case is explicit", category="edge", concept="llm.prompt_structure")
def boundary(s):
    result=s.call("compare_prompt_versions", *({"version":"p3","role":"r","context":"c","task":"t","constraints":[],"format":[]} ,{"version":"p2","role":"r","context":"c","task":"t","constraints":[],"format":[]},10))
    expect.true(isinstance(result,dict), "A valid boundary case must remain structured.")

@check("Hidden contract edge", hidden=True, category="edge", concept="llm.prompt_structure", feedback="Preserve strict validation and the named evidence boundary on valid boundary input.")
def hidden_edge(s):
    got=s.call("compare_prompt_versions", *({"version":"p3","role":"r","context":"c","task":"t","constraints":[],"format":[]} ,{"version":"p2","role":"r","context":"c","task":"t","constraints":[],"format":[]},10))
    expect.equal(got, {"valid_contract":True,"held_out_count":10,"candidate_version":"p3","baseline_version":"p2","promotion":True,"limitations":"one prompt change is evidence only on the declared held-out task"}, what="hidden contract result")

@check("Hidden audit interpretation", hidden=True, category="quality", concept="llm.prompt_structure", feedback="Keep the operational limitation explicit rather than presenting an engineering result as authority.")
def hidden_limit(s):
    got=s.call("compare_prompt_versions", *({"version":"p3","role":"r","context":"c","task":"t","constraints":[],"format":[]} ,{"version":"p2","role":"r","context":"c","task":"t","constraints":[],"format":[]},10))
    expect.true(isinstance(got,dict) and "limitations" in got, "The audit result needs an explicit limitations field.")
