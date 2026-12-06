from qcheck import check, expect

F={"revenue":{"value":80.0,"unit":"GBP_m","period":"FY2026","source_id":"f1","verified":True}}
D=[{"key":"revenue","value":80.0,"unit":"GBP_m","period":"FY2026","text":"Revenue was 80m","claim_type":"fact"}]
M={"facts":F,"draft":D,"analyst":"tobias","thesis_owner":"tobias","requires_suitability":False}

@check("A sourced figure is ready for analyst review", concept="ai.fact_checking_drafts")
def fact(s):
    got=s.call("assess_e6_7",M)
    expect.true(got["ready_for_review"],"The fact matches value, unit and period.")
    expect.equal(got["matched_ids"],["revenue"],what="matched_ids")

@check("A number in the wrong unit mismatches", category="edge", concept="ai.fact_checking_drafts")
def unit(s):
    got=s.call("assess_e6_7",dict(M,draft=[dict(D[0],unit="GBP_k")]))
    expect.equal(got["mismatches"],["revenue"],what="mismatches")

@check("An unverified fact is unsupported", category="edge", concept="ai.memo_pipeline")
def source(s):
    facts={"revenue":dict(F["revenue"],verified=False)}
    got=s.call("assess_e6_7",dict(M,facts=facts))
    expect.equal(got["unsupported_ids"],["revenue"],what="unsupported_ids")

@check("A thesis requires the same named analyst owner", category="edge", concept="ai.analyst_in_the_loop")
def thesis(s):
    draft=D+[{"key":"upside","value":None,"unit":None,"period":None,"text":"Base case","claim_type":"thesis"}]
    got=s.call("assess_e6_7",dict(M,draft=draft,thesis_owner="mira"))
    expect.equal(got["unsupported_ids"],["upside"],what="unsupported_ids")

@check("An owned scenario may advance as research support", concept="ai.analyst_in_the_loop")
def scenario(s):
    draft=D+[{"key":"base","value":None,"unit":None,"period":None,"text":"Base case","claim_type":"scenario"}]
    got=s.call("assess_e6_7",dict(M,draft=draft))
    expect.true(got["ready_for_review"],"The analyst owns the scenario.")

@check("Suitability remains a separate required review", category="quality", concept="ai.memo_pipeline")
def suitability(s):
    got=s.call("assess_e6_7",dict(M,requires_suitability=True))
    expect.true(got["requires_suitability"],"Memo checking does not decide suitability.")

@check("The memo input is unchanged", category="quality", concept="ai.fact_checking_drafts")
def immutable(s):
    m={"facts":{k:dict(v) for k,v in F.items()},"draft":[dict(D[0])],"analyst":"tobias","thesis_owner":"tobias","requires_suitability":False}
    s.expect_no_mutation("assess_e6_7",m)

@check("Hidden", hidden=True, category="edge", concept="ai.memo_pipeline",
       feedback="A claim key not present in evidence is unsupported and must not be invented from nearby memo prose.")
def hidden_missing(s):
    got=s.call("assess_e6_7",dict(M,draft=[dict(D[0],key="ebitda")]))
    expect.equal(got["unsupported_ids"],["ebitda"],what="unsupported_ids")

@check("Hidden", hidden=True, category="quality", concept="ai.analyst_in_the_loop",
       feedback="Scenario and thesis claims are explicitly owned, unlike factual source matches.")
def hidden_owner(s):
    got=s.call("assess_e6_7",dict(M,draft=[{"key":"thesis","value":None,"unit":None,"period":None,"text":"x","claim_type":"thesis"}],analyst="",thesis_owner="tobias"))
    expect.equal(got["unsupported_ids"],["thesis"],what="unsupported_ids")
