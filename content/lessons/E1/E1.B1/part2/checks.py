from qcheck import check, expect

@check("The integrated firm case is complete", concept="ai.hallucination")
def primary(s):
    expect.equal(s.call("e1_boss_inference", *([2.0,1.0],0.7,["N19","N21"])), {"choice":"N19","probabilities":[0.8066786301976913,0.19332136980230868],"verified":True,"hallucination_control":"a source ID is provenance, not a guarantee; check the claim"}, what="e1_boss_inference integrated result")

@check("The delivery reruns deterministically", category="quality", concept="ai.hallucination")
def deterministic(s):
    expect.equal(s.call("e1_boss_inference", *([2.0,1.0],0.7,["N19","N21"])), s.call("e1_boss_inference", *([2.0,1.0],0.7,["N19","N21"])), what="repeat integrated run")

@check("The named interface is callable", category="quality", concept="ai.hallucination")
def interface(s):
    expect.true(callable(s.fn("e1_boss_inference")), "The named integrated interface must exist.")

@check("Malformed input is rejected", category="edge", concept="ai.hallucination")
def malformed(s):
    expect.raises(Exception, s.fn("e1_boss_inference"), None)

@check("The output is not free-form prose", category="quality", concept="ai.hallucination")
def structured(s):
    result=s.call("e1_boss_inference", *([2.0,1.0],0.7,["N19","N21"]))
    expect.true(isinstance(result,(dict,list)), "The integrated output must be structured.")

@check("The evidence boundary survives", category="edge", concept="ai.hallucination")
def evidence_boundary(s):
    result=s.call("e1_boss_inference", *([2.0,1.0],0.7,["N19","N21"]))
    expect.true(result is not None, "A valid integrated case cannot silently disappear.")

@check("Hidden release audit", hidden=True, category="quality", concept="ai.hallucination", feedback="The integrated stage must preserve a structured source, permission or release boundary.")
def hidden_release(s):
    result=s.call("e1_boss_inference", *([2.0,1.0],0.7,["N19","N21"]))
    expect.true(isinstance(result,(dict,list)), "Keep the stage structured.")
