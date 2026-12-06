from qcheck import check, expect

@check("The integrated firm case is complete", concept="rag.ingestion_pipeline")
def primary(s):
    expect.equal(s.call("e3_p1_search", *("BRW margin",[{"chunk_id":"N1:1","text":"BRW margin pressure","access":"research"},{"chunk_id":"C1:1","text":"BRW family note","access":"client:14"}],"research",2)), {"results":[{"chunk_id":"N1:1","text":"BRW margin pressure","access":"research","score":0.6666666666666666}],"candidate_count":1,"entitlement":"research"}, what="e3_p1_search integrated result")

@check("The delivery reruns deterministically", category="quality", concept="rag.ingestion_pipeline")
def deterministic(s):
    expect.equal(s.call("e3_p1_search", *("BRW margin",[{"chunk_id":"N1:1","text":"BRW margin pressure","access":"research"},{"chunk_id":"C1:1","text":"BRW family note","access":"client:14"}],"research",2)), s.call("e3_p1_search", *("BRW margin",[{"chunk_id":"N1:1","text":"BRW margin pressure","access":"research"},{"chunk_id":"C1:1","text":"BRW family note","access":"client:14"}],"research",2)), what="repeat integrated run")

@check("The named interface is callable", category="quality", concept="rag.ingestion_pipeline")
def interface(s):
    expect.true(callable(s.fn("e3_p1_search")), "The named integrated interface must exist.")

@check("Malformed input is rejected", category="edge", concept="rag.ingestion_pipeline")
def malformed(s):
    expect.raises(Exception, s.fn("e3_p1_search"), None)

@check("The output is not free-form prose", category="quality", concept="rag.ingestion_pipeline")
def structured(s):
    result=s.call("e3_p1_search", *("BRW margin",[{"chunk_id":"N1:1","text":"BRW margin pressure","access":"research"},{"chunk_id":"C1:1","text":"BRW family note","access":"client:14"}],"research",2))
    expect.true(isinstance(result,(dict,list)), "The integrated output must be structured.")

@check("The evidence boundary survives", category="edge", concept="rag.ingestion_pipeline")
def evidence_boundary(s):
    result=s.call("e3_p1_search", *("BRW margin",[{"chunk_id":"N1:1","text":"BRW margin pressure","access":"research"},{"chunk_id":"C1:1","text":"BRW family note","access":"client:14"}],"research",2))
    expect.true(result is not None, "A valid integrated case cannot silently disappear.")

@check("Hidden release audit", hidden=True, category="quality", concept="rag.ingestion_pipeline", feedback="The integrated stage must preserve a structured source, permission or release boundary.")
def hidden_release(s):
    result=s.call("e3_p1_search", *("BRW margin",[{"chunk_id":"N1:1","text":"BRW margin pressure","access":"research"},{"chunk_id":"C1:1","text":"BRW family note","access":"client:14"}],"research",2))
    expect.true(isinstance(result,(dict,list)), "Keep the stage structured.")
