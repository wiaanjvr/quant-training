from qcheck import check, expect

T={"company_id":"NB","sensitivity":"public","as_of":20261205,"turns":[
 {"speaker":"CFO","timestamp_s":10,"kind":"reported","text":"Revenue was 80m","value":80.0,"unit":"GBP_m","source_start_s":0,"source_end_s":20},
 {"speaker":"CEO","timestamp_s":30,"kind":"tone","text":"We are confident","value":None,"unit":None,"source_start_s":25,"source_end_s":35},
 {"speaker":"Chair","timestamp_s":50,"kind":"action","text":"Check capex note","value":None,"unit":None,"source_start_s":45,"source_end_s":55,"owner":"tobias","due_day":"2026-12-08"}]}

@check("Reported value and tone are separated", concept="ai.tone_vs_substance")
def separate(s):
    got=s.call("assess_e6_4",T)
    expect.close(got["reported"][0]["value"],80.0,kind="numerical",what="value")
    expect.equal(got["tone"][0]["speaker"],"CEO",what="speaker")

@check("A meeting action needs an owner and due date", category="edge", concept="ai.meeting_minutes")
def action(s):
    turns=[dict(T["turns"][2],owner=None)]
    got=s.call("assess_e6_4",dict(T,turns=turns))
    expect.equal(got["actions"],[],what="actions")
    expect.equal(got["unsupported"],[50],what="unsupported")

@check("A numeric statement without a unit is unsupported", category="edge", concept="ai.transcript_analysis")
def unit(s):
    got=s.call("assess_e6_4",dict(T,turns=[dict(T["turns"][0],unit=None)]))
    expect.equal(got["reported"],[],what="reported")

@check("The source timestamp must contain the spoken turn", category="edge", concept="ai.transcript_analysis")
def source(s):
    got=s.call("assess_e6_4",dict(T,turns=[dict(T["turns"][0],source_end_s=5)]))
    expect.equal(got["unsupported"],[10],what="unsupported")

@check("Guidance remains distinct from reported facts", concept="ai.tone_vs_substance")
def guidance(s):
    turn=dict(T["turns"][0],kind="guidance",text="Guidance is 85m",value=85.0,timestamp_s=20)
    got=s.call("assess_e6_4",dict(T,turns=[turn]))
    expect.equal(got["reported"],[],what="reported")
    expect.equal(got["guidance"][0]["value"],85.0,what="value")

@check("Confidential meeting material requires review", category="edge", concept="ai.meeting_minutes")
def confidential(s):
    expect.true(s.call("assess_e6_4",dict(T,sensitivity="confidential"))["review_required"],"Confidential notes require review.")

@check("The transcript input is preserved", category="quality", concept="ai.transcript_analysis")
def immutable(s):
    t=dict(T,turns=[dict(x) for x in T["turns"]]); s.expect_no_mutation("assess_e6_4",t)

@check("Hidden", hidden=True, category="edge", concept="ai.tone_vs_substance",
       feedback="A non-numeric or boolean value cannot support a reported or guidance metric.")
def hidden_number(s):
    got=s.call("assess_e6_4",dict(T,turns=[dict(T["turns"][0],value=True)]))
    expect.equal(got["unsupported"],[10],what="unsupported")

@check("Hidden", hidden=True, category="quality", concept="ai.meeting_minutes",
       feedback="Unknown transcript labels are contract errors, not free-form categories to infer later.")
def hidden_kind(s):
    expect.raises(ValueError,s.fn("assess_e6_4"),dict(T,turns=[dict(T["turns"][0],kind="sentiment")]))
