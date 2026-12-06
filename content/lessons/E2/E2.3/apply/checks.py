from qcheck import check, expect

@check("The firm case follows the lesson mechanism", concept="llm.json_schema")
def primary(s):
    expect.equal(s.call("extract_fact_sheets", *([{"fund_id":"VH-14","fee_bps":65,"currency":"GBP"},{"fund_id":"X","fee_bps":-1,"currency":"GBP"}],1)), {"valid":[{"fund_id":"VH-14","fee_bps":65,"currency":"GBP","validated":True}],"failed":[{"index":1,"error":"fee_bps must be 0..1000 bps","action":"repair"}],"attempt_budget":1}, what="extract_fact_sheets primary result")

@check("The interface is callable", category="quality", concept="llm.json_schema")
def interface(s):
    expect.true(callable(s.fn("extract_fact_sheets")), "extract_fact_sheets must be callable")

@check("The same versioned input is deterministic", category="quality", concept="llm.json_schema")
def repeat(s):
    expect.equal(s.call("extract_fact_sheets", *([{"fund_id":"VH-14","fee_bps":65,"currency":"GBP"},{"fund_id":"X","fee_bps":-1,"currency":"GBP"}],1)), s.call("extract_fact_sheets", *([{"fund_id":"VH-14","fee_bps":65,"currency":"GBP"},{"fund_id":"X","fee_bps":-1,"currency":"GBP"}],1)), what="repeated run")

@check("Malformed outer input fails clearly", category="edge", concept="llm.json_schema")
def malformed(s):
    expect.raises(Exception, s.fn("extract_fact_sheets"), None)

@check("The result is reviewable data rather than model prose", category="quality", concept="llm.json_schema")
def reviewable(s):
    expect.true(isinstance(s.call("extract_fact_sheets", *([{"fund_id":"VH-14","fee_bps":65,"currency":"GBP"},{"fund_id":"X","fee_bps":-1,"currency":"GBP"}],1)), dict), "Return a named dictionary contract.")

@check("Boundary case is explicit", category="edge", concept="llm.json_schema")
def boundary(s):
    result=s.call("extract_fact_sheets", *([{"fund_id":"VH-14","fee_bps":65,"currency":"GBP"},{"fund_id":"X","fee_bps":-1,"currency":"GBP"}],1))
    expect.true(isinstance(result,dict), "A valid boundary case must remain structured.")

@check("Hidden contract edge", hidden=True, category="edge", concept="llm.json_schema", feedback="Preserve strict validation and the named evidence boundary on valid boundary input.")
def hidden_edge(s):
    got=s.call("extract_fact_sheets", *([{"fund_id":"VH-14","fee_bps":65,"currency":"GBP"},{"fund_id":"X","fee_bps":-1,"currency":"GBP"}],1))
    expect.equal(got, {"valid":[{"fund_id":"VH-14","fee_bps":65,"currency":"GBP","validated":True}],"failed":[{"index":1,"error":"fee_bps must be 0..1000 bps","action":"repair"}],"attempt_budget":1}, what="hidden contract result")
