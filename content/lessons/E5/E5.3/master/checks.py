from qcheck import check, expect

SPAN={"span_id":"s1","parent_id":None,"kind":"model","duration_ms":800,"tokens":2000,
      "cost_usd":0.03,"status":"ok","prompt":"Mrs Vela has 8m","client_number":"CL-9","source_id":"src-1"}
TRACE={"trace_id":"t1","purpose":"memo","spans":[SPAN],"retention_days":7}

@check("Raw prompt and client number are removed", concept="prod.trace_privacy")
def redact(s):
    got=s.call("assess_e5_3",TRACE); span=got["spans"][0]
    expect.true("prompt" not in span and "client_number" not in span,"Sensitive raw fields must be removed.")
    expect.equal(len(span["principal_hash"]),12,what="principal_hash")

@check("Trace totals preserve operational measurements", category="numerical", concept="prod.ai_metrics")
def totals(s):
    got=s.call("assess_e5_3",TRACE)
    expect.close(got["duration_ms"],800.0,kind="numerical",what="duration_ms")
    expect.equal(got["tokens"],2000,what="tokens")

@check("Parent spans must be present", category="edge", concept="prod.llm_tracing")
def parent(s):
    second=dict(SPAN,span_id="s2",parent_id="s1")
    expect.equal(s.call("assess_e5_3",dict(TRACE,spans=[SPAN,second]))["span_count"],2,what="span_count")
    expect.raises(ValueError,s.fn("assess_e5_3"),dict(TRACE,spans=[dict(SPAN,parent_id="missing")]))

@check("Duplicate span ids are rejected", category="edge", concept="prod.llm_tracing")
def duplicate(s):
    expect.raises(ValueError,s.fn("assess_e5_3"),dict(TRACE,spans=[SPAN,SPAN]))

@check("Unknown span kinds cannot enter the trace", category="edge", concept="prod.llm_tracing")
def kind(s):
    expect.raises(ValueError,s.fn("assess_e5_3"),dict(TRACE,spans=[dict(SPAN,kind="database_dump")]))

@check("Long retention is blocked by policy", category="edge", concept="prod.trace_privacy")
def retention(s):
    expect.raises(ValueError,s.fn("assess_e5_3"),dict(TRACE,retention_days=31))

@check("Cost, tokens and source remain attributable", category="quality", concept="prod.ai_metrics")
def fields(s):
    got=s.call("assess_e5_3",TRACE)["spans"][0]
    expect.equal(got["source_id"],"src-1",what="source_id")
    expect.close(got["cost_usd"],0.03,kind="numerical",what="cost_usd")

@check("Hidden", hidden=True, category="edge", concept="prod.trace_privacy",
       feedback="A principal hash must be stable for the same identifier but absent fields must not be converted into a shared hash.")
def hidden_hash(s):
    one=s.call("assess_e5_3",TRACE)["spans"][0]["principal_hash"]
    two=s.call("assess_e5_3",TRACE)["spans"][0]["principal_hash"]
    expect.equal(one,two,what="principal_hash")

@check("Hidden", hidden=True, category="quality", concept="prod.llm_tracing",
       feedback="Metrics belong to each span and must be finite non-negative values before aggregation.")
def hidden_metric(s):
    expect.raises(ValueError,s.fn("assess_e5_3"),dict(TRACE,spans=[dict(SPAN,duration_ms=-1)]))
