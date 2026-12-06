from qcheck import check, expect

@check("The firm retrieval case is correct", concept="rag.parsing")
def primary(s):
    expect.equal(s.call("idempotent_ingest", *(([{"source_id":"N-14","content":"Revenue GBP 12m.","source_date":"2025-04-10","access":"research","parser_version":"pdf-v2"}]),)), {"records":[{"source_id":"N-14","content":"Revenue GBP 12m.","source_date":"2025-04-10","access":"research","parser_version":"pdf-v2","content_hash":"13a61a7e3bd5670ca27f236823da70e0f237dadc9610e0c84b171f48173559f3","status":"ready"}],"duplicate_count":0}, what="idempotent_ingest firm case")

@check("The interface is callable", category="quality", concept="rag.parsing")
def interface(s):
    expect.true(callable(s.fn("idempotent_ingest")), "idempotent_ingest must be callable")

@check("Identical evidence and configuration rerun deterministically", category="quality", concept="rag.parsing")
def deterministic(s):
    expect.equal(s.call("idempotent_ingest", *(([{"source_id":"N-14","content":"Revenue GBP 12m.","source_date":"2025-04-10","access":"research","parser_version":"pdf-v2"}]),)), s.call("idempotent_ingest", *(([{"source_id":"N-14","content":"Revenue GBP 12m.","source_date":"2025-04-10","access":"research","parser_version":"pdf-v2"}]),)), what="repeat result")

@check("Malformed input is not guessed into an answer", category="edge", concept="rag.parsing")
def malformed(s):
    expect.raises(Exception, s.fn("idempotent_ingest"), "malformed")

@check("The output remains structured audit data", category="quality", concept="rag.parsing")
def structured(s):
    got=s.call("idempotent_ingest", *(([{"source_id":"N-14","content":"Revenue GBP 12m.","source_date":"2025-04-10","access":"research","parser_version":"pdf-v2"}]),))
    expect.true(isinstance(got, (dict,list)), "Return structured records for review.")

@check("A documented metric, source, citation or permission boundary remains explicit", category="edge", concept="rag.parsing")
def boundary(s):
    got=s.call("idempotent_ingest", *(([{"source_id":"N-14","content":"Revenue GBP 12m.","source_date":"2025-04-10","access":"research","parser_version":"pdf-v2"}]),))
    expect.true(got is not None, "The valid boundary case must not collapse to an absent result.")

@check("Hidden retrieval boundary", hidden=True, category="edge", concept="rag.parsing", feedback="Check the evidence boundary with the same metadata, rank, citation or permission contract implied by the brief.")
def hidden_boundary(s):
    got=s.call("idempotent_ingest", *(([{"source_id":"N-14","content":"Revenue GBP 12m.","source_date":"2025-04-10","access":"research","parser_version":"pdf-v2"}]),))
    expect.equal(got, {"records":[{"source_id":"N-14","content":"Revenue GBP 12m.","source_date":"2025-04-10","access":"research","parser_version":"pdf-v2","content_hash":"13a61a7e3bd5670ca27f236823da70e0f237dadc9610e0c84b171f48173559f3","status":"ready"}],"duplicate_count":0}, what="hidden boundary result")
