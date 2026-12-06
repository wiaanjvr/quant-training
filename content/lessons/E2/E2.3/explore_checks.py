from qcheck import check, expect

@check("Experiment e1 exposes the control", id="e1", concept="llm.json_schema")
def e1(s):
    expect.true(s.var("valid_record").fund_id == "VH-14" and s.var("valid_record").fee_bps == 65, "Complete the named experiment and inspect the resulting value.")

@check("Experiment e2 exposes the control", id="e2", concept="llm.json_schema")
def e2(s):
    expect.true(s.var("max_attempts") == 2, "Complete the named experiment and inspect the resulting value.")

@check("Experiment e3 exposes the control", id="e3", concept="llm.json_schema")
def e3(s):
    expect.true(s.var("units") == "bps", "Complete the named experiment and inspect the resulting value.")

@check("A human owner is named", id="e4", concept="llm.json_schema")
def e4(s):
    expect.true(s.var("review_owner") == "authorised_analyst", "Set review_owner to authorised_analyst.")
