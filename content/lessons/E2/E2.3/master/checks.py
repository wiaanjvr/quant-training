from qcheck import check, expect

@check("The firm case follows the lesson mechanism", concept="llm.json_schema")
def primary(s):
    expect.equal(s.call("validate_extraction_batch", *([{"fund_id":"VH-14","fee_bps":65,"currency":"GBP"}],2)), {"valid":[{"fund_id":"VH-14","fee_bps":65,"currency":"GBP","validated":True}],"failed":[],"attempt_budget":2,"raw_record_count":1,"success_rate":1.0,"limitations":"schema validation proves shape and constraints, not source truth"}, what="validate_extraction_batch primary result")

@check("The interface is callable", category="quality", concept="llm.json_schema")
def interface(s):
    expect.true(callable(s.fn("validate_extraction_batch")), "validate_extraction_batch must be callable")

@check("The same versioned input is deterministic", category="quality", concept="llm.json_schema")
def repeat(s):
    expect.equal(s.call("validate_extraction_batch", *([{"fund_id":"VH-14","fee_bps":65,"currency":"GBP"}],2)), s.call("validate_extraction_batch", *([{"fund_id":"VH-14","fee_bps":65,"currency":"GBP"}],2)), what="repeated run")

@check("Malformed outer input fails clearly", category="edge", concept="llm.json_schema")
def malformed(s):
    expect.raises(Exception, s.fn("validate_extraction_batch"), None)

@check("The result is reviewable data rather than model prose", category="quality", concept="llm.json_schema")
def reviewable(s):
    expect.true(isinstance(s.call("validate_extraction_batch", *([{"fund_id":"VH-14","fee_bps":65,"currency":"GBP"}],2)), dict), "Return a named dictionary contract.")

@check("Boundary case is explicit", category="edge", concept="llm.json_schema")
def boundary(s):
    result=s.call("validate_extraction_batch", *([{"fund_id":"VH-14","fee_bps":65,"currency":"GBP"}],2))
    expect.true(isinstance(result,dict), "A valid boundary case must remain structured.")

@check("Hidden contract edge", hidden=True, category="edge", concept="llm.json_schema", feedback="Preserve strict validation and the named evidence boundary on valid boundary input.")
def hidden_edge(s):
    got=s.call("validate_extraction_batch", *([{"fund_id":"VH-14","fee_bps":65,"currency":"GBP"}],2))
    expect.equal(got, {"valid":[{"fund_id":"VH-14","fee_bps":65,"currency":"GBP","validated":True}],"failed":[],"attempt_budget":2,"raw_record_count":1,"success_rate":1.0,"limitations":"schema validation proves shape and constraints, not source truth"}, what="hidden contract result")

@check("Hidden audit interpretation", hidden=True, category="quality", concept="llm.json_schema", feedback="Keep the operational limitation explicit rather than presenting an engineering result as authority.")
def hidden_limit(s):
    got=s.call("validate_extraction_batch", *([{"fund_id":"VH-14","fee_bps":65,"currency":"GBP"}],2))
    expect.true(isinstance(got,dict) and "limitations" in got, "The audit result needs an explicit limitations field.")
