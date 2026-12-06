from qcheck import check, expect

@check("The integrated firm case is complete", concept="llm.structured_outputs")
def primary(s):
    expect.equal(s.call("e2_boss_extract_fact", *(({"fund_id":"VH-14","fee_bps":65,"currency":"GBP","benchmark":"VH UK Equity"}),)), {"fund_id":"VH-14","fee_bps":65,"currency":"GBP","benchmark":"VH UK Equity","source_checked":False,"validated":True}, what="e2_boss_extract_fact integrated result")

@check("The delivery reruns deterministically", category="quality", concept="llm.structured_outputs")
def deterministic(s):
    expect.equal(s.call("e2_boss_extract_fact", *(({"fund_id":"VH-14","fee_bps":65,"currency":"GBP","benchmark":"VH UK Equity"}),)), s.call("e2_boss_extract_fact", *(({"fund_id":"VH-14","fee_bps":65,"currency":"GBP","benchmark":"VH UK Equity"}),)), what="repeat integrated run")

@check("The named interface is callable", category="quality", concept="llm.structured_outputs")
def interface(s):
    expect.true(callable(s.fn("e2_boss_extract_fact")), "The named integrated interface must exist.")

@check("Malformed input is rejected", category="edge", concept="llm.structured_outputs")
def malformed(s):
    expect.raises(Exception, s.fn("e2_boss_extract_fact"), None)

@check("The output is not free-form prose", category="quality", concept="llm.structured_outputs")
def structured(s):
    result=s.call("e2_boss_extract_fact", *(({"fund_id":"VH-14","fee_bps":65,"currency":"GBP","benchmark":"VH UK Equity"}),))
    expect.true(isinstance(result,(dict,list)), "The integrated output must be structured.")

@check("The evidence boundary survives", category="edge", concept="llm.structured_outputs")
def evidence_boundary(s):
    result=s.call("e2_boss_extract_fact", *(({"fund_id":"VH-14","fee_bps":65,"currency":"GBP","benchmark":"VH UK Equity"}),))
    expect.true(result is not None, "A valid integrated case cannot silently disappear.")

@check("Hidden release audit", hidden=True, category="quality", concept="llm.structured_outputs", feedback="The integrated stage must preserve a structured source, permission or release boundary.")
def hidden_release(s):
    result=s.call("e2_boss_extract_fact", *(({"fund_id":"VH-14","fee_bps":65,"currency":"GBP","benchmark":"VH UK Equity"}),))
    expect.true(isinstance(result,(dict,list)), "Keep the stage structured.")
