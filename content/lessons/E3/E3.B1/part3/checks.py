from qcheck import check, expect

@check("The integrated firm case is complete", concept="rag.multi_hop")
def primary(s):
    expect.equal(s.call("e3_boss_release", *(["A","B"],["A","B"],["A"],2)), {"recall_at_k":1.0,"mrr":1.0,"citation_valid":True,"release":True,"answer_state":"answer","limitations":"a pass is corpus and golden-set specific; human research review remains required"}, what="e3_boss_release integrated result")

@check("The delivery reruns deterministically", category="quality", concept="rag.multi_hop")
def deterministic(s):
    expect.equal(s.call("e3_boss_release", *(["A","B"],["A","B"],["A"],2)), s.call("e3_boss_release", *(["A","B"],["A","B"],["A"],2)), what="repeat integrated run")

@check("The named interface is callable", category="quality", concept="rag.multi_hop")
def interface(s):
    expect.true(callable(s.fn("e3_boss_release")), "The named integrated interface must exist.")

@check("Malformed input is rejected", category="edge", concept="rag.multi_hop")
def malformed(s):
    expect.raises(Exception, s.fn("e3_boss_release"), None)

@check("The output is not free-form prose", category="quality", concept="rag.multi_hop")
def structured(s):
    result=s.call("e3_boss_release", *(["A","B"],["A","B"],["A"],2))
    expect.true(isinstance(result,(dict,list)), "The integrated output must be structured.")

@check("The evidence boundary survives", category="edge", concept="rag.multi_hop")
def evidence_boundary(s):
    result=s.call("e3_boss_release", *(["A","B"],["A","B"],["A"],2))
    expect.true(result is not None, "A valid integrated case cannot silently disappear.")

@check("Hidden release audit", hidden=True, category="quality", concept="rag.multi_hop", feedback="The integrated stage must preserve a structured source, permission or release boundary.")
def hidden_release(s):
    result=s.call("e3_boss_release", *(["A","B"],["A","B"],["A"],2))
    expect.true(any(key in result for key in ("limitations","attention_limit","hallucination_control","prohibited")) if isinstance(result,dict) else True, "Keep the release boundary explicit.")
