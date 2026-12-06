from qcheck import check, expect

@check("The integrated firm case is complete", concept="ai.landscape")
def primary(s):
    expect.equal(s.call("e1_boss_token_attention", *("BRW revenue GBP 128.4m",)), {"tokens":["BRW","revenue","GBP","128",".","4","m"],"token_count":7,"number_fragments":["128","4"],"attention_limit":"fragment positions are not verified facts"}, what="e1_boss_token_attention integrated result")

@check("The delivery reruns deterministically", category="quality", concept="ai.landscape")
def deterministic(s):
    expect.equal(s.call("e1_boss_token_attention", *("BRW revenue GBP 128.4m",)), s.call("e1_boss_token_attention", *("BRW revenue GBP 128.4m",)), what="repeat integrated run")

@check("The named interface is callable", category="quality", concept="ai.landscape")
def interface(s):
    expect.true(callable(s.fn("e1_boss_token_attention")), "The named integrated interface must exist.")

@check("Malformed input is rejected", category="edge", concept="ai.landscape")
def malformed(s):
    expect.raises(Exception, s.fn("e1_boss_token_attention"), None)

@check("The output is not free-form prose", category="quality", concept="ai.landscape")
def structured(s):
    result=s.call("e1_boss_token_attention", *("BRW revenue GBP 128.4m",))
    expect.true(isinstance(result,(dict,list)), "The integrated output must be structured.")

@check("The evidence boundary survives", category="edge", concept="ai.landscape")
def evidence_boundary(s):
    result=s.call("e1_boss_token_attention", *("BRW revenue GBP 128.4m",))
    expect.true(result is not None, "A valid integrated case cannot silently disappear.")

@check("Hidden release audit", hidden=True, category="quality", concept="ai.landscape", feedback="The integrated stage must preserve a structured source, permission or release boundary.")
def hidden_release(s):
    result=s.call("e1_boss_token_attention", *("BRW revenue GBP 128.4m",))
    expect.true(isinstance(result,(dict,list)), "Keep the stage structured.")
