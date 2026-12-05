from qcheck import check, expect

@check("The Pydantic record is complete", concept="llm.json_schema")
def primary(s):
    got=s.call("implement_e2_3",{"fund_name":"Aster Fund","fee_bps":75,"benchmark":"Gilt index"})
    expect.equal(got["fund_name"],"Aster Fund",what="fund_name")

@check("Negative fees are rejected", category="edge", concept="llm.json_schema")
def invalid(s):
    expect.raises(ValueError,s.fn("implement_e2_3"),{"fund_name":"Aster Fund","fee_bps":-1,"benchmark":"Gilt index"})

@check("The result remains auditable", category="quality", concept="llm.json_schema")
def complete(s):
    expect.true(callable(s.fn("implement_e2_3")), "The interface must remain callable.")

@check("Hidden check", hidden=True, category="edge", concept="llm.validation_retry", feedback="Validate every Pydantic field and reject invalid fee or name data.")
def hidden(s):
    expect.raises(ValueError,s.fn("implement_e2_3"),{"fund_name":"","fee_bps":50,"benchmark":"Index"})
