from qcheck import check, expect

@check("The integrated firm case is complete", concept="rag.golden_sets")
def primary(s):
    expect.equal(s.call("e3_p1_ingest", *(([{"id":"N1","text":"Revenue GBP 12m","date":"2025-04-10","access":"research"}]),)), {"chunks":[{"id":"N1","text":"Revenue GBP 12m","date":"2025-04-10","access":"research","hash":"df2778c9b9071f37c68c8e96a5058364f9cbeb39aedce029ec0e0080d6edef7a","chunk_id":"N1:1"}],"duplicate_count":0,"metadata_required":["id","date","access"]}, what="e3_p1_ingest integrated result")

@check("The delivery reruns deterministically", category="quality", concept="rag.golden_sets")
def deterministic(s):
    expect.equal(s.call("e3_p1_ingest", *(([{"id":"N1","text":"Revenue GBP 12m","date":"2025-04-10","access":"research"}]),)), s.call("e3_p1_ingest", *(([{"id":"N1","text":"Revenue GBP 12m","date":"2025-04-10","access":"research"}]),)), what="repeat integrated run")

@check("The named interface is callable", category="quality", concept="rag.golden_sets")
def interface(s):
    expect.true(callable(s.fn("e3_p1_ingest")), "The named integrated interface must exist.")

@check("Malformed input is rejected", category="edge", concept="rag.golden_sets")
def malformed(s):
    expect.raises(Exception, s.fn("e3_p1_ingest"), None)

@check("The output is not free-form prose", category="quality", concept="rag.golden_sets")
def structured(s):
    result=s.call("e3_p1_ingest", *(([{"id":"N1","text":"Revenue GBP 12m","date":"2025-04-10","access":"research"}]),))
    expect.true(isinstance(result,(dict,list)), "The integrated output must be structured.")

@check("The evidence boundary survives", category="edge", concept="rag.golden_sets")
def evidence_boundary(s):
    result=s.call("e3_p1_ingest", *(([{"id":"N1","text":"Revenue GBP 12m","date":"2025-04-10","access":"research"}]),))
    expect.true(result is not None, "A valid integrated case cannot silently disappear.")

@check("Hidden release audit", hidden=True, category="quality", concept="rag.golden_sets", feedback="The integrated stage must preserve a structured source, permission or release boundary.")
def hidden_release(s):
    result=s.call("e3_p1_ingest", *(([{"id":"N1","text":"Revenue GBP 12m","date":"2025-04-10","access":"research"}]),))
    expect.true(isinstance(result,(dict,list)), "Keep the stage structured.")
