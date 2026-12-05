from qcheck import check, expect

@check("Supported evidence is detected", concept="ai.hallucination")
def primary(s):
    got=s.call("e1_boss_invention_check",["profit rose 12 percent"],"The firm record says profit rose 12 percent")
    expect.true(got["supported"] and not got["hallucination_risk"],"Supplied evidence should support the summary.")

@check("Unsupported text is flagged", category="edge", concept="ai.hallucination")
def unsupported(s):
    got=s.call("e1_boss_invention_check",["document 8"],"document 9 reports record profit")
    expect.true(got["hallucination_risk"],"A claim absent from evidence must remain risky.")

@check("Evidence count is complete", category="quality", concept="ai.hallucination")
def complete(s):
    got=s.call("e1_boss_invention_check",["a","b"],"a")
    expect.equal(got["evidence_count"],2,what="evidence_count")

@check("Hidden check", hidden=True, category="correctness", concept="ai.hallucination", feedback="Compare the summary with supplied evidence and report support and hallucination risk.")
def hidden_one(s):
    got=s.call("e1_boss_invention_check",["GBP 10"],"GBP 10")
    expect.true(got["supported"],"Exact supplied evidence should support the summary.")

@check("Hidden edge check", hidden=True, category="edge", concept="ai.hallucination", feedback="Reject empty evidence and do not claim support without evidence.")
def hidden_two(s):
    expect.raises(ValueError,s.fn("e1_boss_invention_check"),[],"summary")
