from qcheck import check, expect

@check("The integrated firm case is complete", concept="llm.token_costs")
def primary(s):
    expect.equal(s.call("e2_boss_service", *({"fund_id":"VH-14","fee_bps":65,"currency":"GBP","benchmark":"VH UK Equity"},0.93,0.01)), {"record":{"fund_id":"VH-14","fee_bps":65,"currency":"GBP","benchmark":"VH UK Equity","source_checked":False,"validated":True},"route":"compact","approved":True,"cost_usd":0.00348,"human_owner":"Camille's team","limitations":"schema pass and a held-out score do not prove every future source or client use"}, what="e2_boss_service integrated result")

@check("The delivery reruns deterministically", category="quality", concept="llm.token_costs")
def deterministic(s):
    expect.equal(s.call("e2_boss_service", *({"fund_id":"VH-14","fee_bps":65,"currency":"GBP","benchmark":"VH UK Equity"},0.93,0.01)), s.call("e2_boss_service", *({"fund_id":"VH-14","fee_bps":65,"currency":"GBP","benchmark":"VH UK Equity"},0.93,0.01)), what="repeat integrated run")

@check("The named interface is callable", category="quality", concept="llm.token_costs")
def interface(s):
    expect.true(callable(s.fn("e2_boss_service")), "The named integrated interface must exist.")

@check("Malformed input is rejected", category="edge", concept="llm.token_costs")
def malformed(s):
    expect.raises(Exception, s.fn("e2_boss_service"), None)

@check("The output is not free-form prose", category="quality", concept="llm.token_costs")
def structured(s):
    result=s.call("e2_boss_service", *({"fund_id":"VH-14","fee_bps":65,"currency":"GBP","benchmark":"VH UK Equity"},0.93,0.01))
    expect.true(isinstance(result,(dict,list)), "The integrated output must be structured.")

@check("The evidence boundary survives", category="edge", concept="llm.token_costs")
def evidence_boundary(s):
    result=s.call("e2_boss_service", *({"fund_id":"VH-14","fee_bps":65,"currency":"GBP","benchmark":"VH UK Equity"},0.93,0.01))
    expect.true(result is not None, "A valid integrated case cannot silently disappear.")

@check("Hidden release audit", hidden=True, category="quality", concept="llm.token_costs", feedback="The integrated stage must preserve a structured source, permission or release boundary.")
def hidden_release(s):
    result=s.call("e2_boss_service", *({"fund_id":"VH-14","fee_bps":65,"currency":"GBP","benchmark":"VH UK Equity"},0.93,0.01))
    expect.true(any(key in result for key in ("limitations","attention_limit","hallucination_control","prohibited")) if isinstance(result,dict) else True, "Keep the release boundary explicit.")
