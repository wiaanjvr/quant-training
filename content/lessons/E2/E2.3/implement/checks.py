from qcheck import check, expect

@check("The firm case follows the lesson mechanism", concept="llm.json_schema")
def primary(s):
    expect.equal(s.call("validate_fact_sheet", *({"fund_id":"VH-14","fee_bps":65,"currency":"GBP"},)), {"fund_id":"VH-14","fee_bps":65,"currency":"GBP","validated":True}, what="validate_fact_sheet primary result")

@check("The interface is callable", category="quality", concept="llm.json_schema")
def interface(s):
    expect.true(callable(s.fn("validate_fact_sheet")), "validate_fact_sheet must be callable")

@check("The same versioned input is deterministic", category="quality", concept="llm.json_schema")
def repeat(s):
    expect.equal(s.call("validate_fact_sheet", *({"fund_id":"VH-14","fee_bps":65,"currency":"GBP"},)), s.call("validate_fact_sheet", *({"fund_id":"VH-14","fee_bps":65,"currency":"GBP"},)), what="repeated run")

@check("Malformed outer input fails clearly", category="edge", concept="llm.json_schema")
def malformed(s):
    expect.raises(Exception, s.fn("validate_fact_sheet"), None)

@check("The result is reviewable data rather than model prose", category="quality", concept="llm.json_schema")
def reviewable(s):
    expect.true(isinstance(s.call("validate_fact_sheet", *({"fund_id":"VH-14","fee_bps":65,"currency":"GBP"},)), dict), "Return a named dictionary contract.")

@check("Boundary case is explicit", category="edge", concept="llm.json_schema")
def boundary(s):
    result=s.call("validate_fact_sheet", *({"fund_id":"VH-14","fee_bps":65,"currency":"GBP"},))
    expect.true(isinstance(result,dict), "A valid boundary case must remain structured.")

@check("Hidden contract edge", hidden=True, category="edge", concept="llm.json_schema", feedback="Preserve strict validation and the named evidence boundary on valid boundary input.")
def hidden_edge(s):
    got=s.call("validate_fact_sheet", *({"fund_id":"VH-14","fee_bps":65,"currency":"GBP"},))
    expect.equal(got, {"fund_id":"VH-14","fee_bps":65,"currency":"GBP","validated":True}, what="hidden contract result")
