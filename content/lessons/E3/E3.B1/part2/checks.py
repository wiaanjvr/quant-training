from qcheck import check, expect

@check("The integrated firm case is complete", concept="rag.abstention")
def primary(s):
    expect.equal(s.call("e3_boss_secure_hybrid", *("BRW margin",[{"id":"N19","text":"BRW margin cyclical","date":"2019","access":"research"},{"id":"C","text":"client BRW margin","date":"2020","access":"client:14"}],["research"],2020)), {"results":[{"id":"N19","text":"BRW margin cyclical","date":"2019","access":"research","score":2}],"abstain":False,"filter":{"access":["research"],"as_of":2020}}, what="e3_boss_secure_hybrid integrated result")

@check("The delivery reruns deterministically", category="quality", concept="rag.abstention")
def deterministic(s):
    expect.equal(s.call("e3_boss_secure_hybrid", *("BRW margin",[{"id":"N19","text":"BRW margin cyclical","date":"2019","access":"research"},{"id":"C","text":"client BRW margin","date":"2020","access":"client:14"}],["research"],2020)), s.call("e3_boss_secure_hybrid", *("BRW margin",[{"id":"N19","text":"BRW margin cyclical","date":"2019","access":"research"},{"id":"C","text":"client BRW margin","date":"2020","access":"client:14"}],["research"],2020)), what="repeat integrated run")

@check("The named interface is callable", category="quality", concept="rag.abstention")
def interface(s):
    expect.true(callable(s.fn("e3_boss_secure_hybrid")), "The named integrated interface must exist.")

@check("Malformed input is rejected", category="edge", concept="rag.abstention")
def malformed(s):
    expect.raises(Exception, s.fn("e3_boss_secure_hybrid"), None)

@check("The output is not free-form prose", category="quality", concept="rag.abstention")
def structured(s):
    result=s.call("e3_boss_secure_hybrid", *("BRW margin",[{"id":"N19","text":"BRW margin cyclical","date":"2019","access":"research"},{"id":"C","text":"client BRW margin","date":"2020","access":"client:14"}],["research"],2020))
    expect.true(isinstance(result,(dict,list)), "The integrated output must be structured.")

@check("The evidence boundary survives", category="edge", concept="rag.abstention")
def evidence_boundary(s):
    result=s.call("e3_boss_secure_hybrid", *("BRW margin",[{"id":"N19","text":"BRW margin cyclical","date":"2019","access":"research"},{"id":"C","text":"client BRW margin","date":"2020","access":"client:14"}],["research"],2020))
    expect.true(result is not None, "A valid integrated case cannot silently disappear.")

@check("Hidden release audit", hidden=True, category="quality", concept="rag.abstention", feedback="The integrated stage must preserve a structured source, permission or release boundary.")
def hidden_release(s):
    result=s.call("e3_boss_secure_hybrid", *("BRW margin",[{"id":"N19","text":"BRW margin cyclical","date":"2019","access":"research"},{"id":"C","text":"client BRW margin","date":"2020","access":"client:14"}],["research"],2020))
    expect.true(isinstance(result,(dict,list)), "Keep the stage structured.")
