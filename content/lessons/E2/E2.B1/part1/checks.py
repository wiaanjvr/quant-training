from qcheck import check, expect

@check("Valid fact-sheet records are extracted", concept="llm.structured_outputs")
def primary(s):
    got=s.call("e2_boss_extract",[{"fund_name":"Aster Fund","fee_bps":75,"benchmark":"Gilt index"}])
    expect.equal(got["count"],1,what="count")
    expect.equal(got["records"][0]["fund_name"],"Aster Fund",what="fund_name")

@check("Negative fee rates are rejected", category="edge", concept="llm.structured_outputs")
def invalid(s):
    expect.raises(ValueError,s.fn("e2_boss_extract"),[{"fund_name":"Aster Fund","fee_bps":-1,"benchmark":"Gilt index"}])

@check("Missing schema fields are rejected", category="quality", concept="llm.structured_outputs")
def missing(s):
    expect.raises(ValueError,s.fn("e2_boss_extract"),[{"fund_name":"Aster Fund","fee_bps":75}])

@check("Hidden check", hidden=True, category="correctness", concept="llm.structured_outputs", feedback="Validate every record through the Pydantic schema and return only structured fields.")
def hidden_one(s):
    got=s.call("e2_boss_extract",[{"fund_name":"Cedar Fund","fee_bps":50.0,"benchmark":"Equity index"}])
    expect.close(got["records"][0]["fee_bps"],50.0,kind="numerical",what="fee_bps")

@check("Hidden edge check", hidden=True, category="edge", concept="llm.validation_retry", feedback="Reject an empty record list instead of returning an empty success result.")
def hidden_two(s):
    expect.raises(ValueError,s.fn("e2_boss_extract"),[])
