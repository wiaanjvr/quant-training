from qcheck import check, expect

@check("The complete controlled scenario is ready", concept="prod.ai_reference_architecture", feedback="A ready decision requires quality, coverage, source verification, human sign-off and low risk to pass together.")
def ready(s):
    scenario={"quality":0.9,"coverage":0.85,"source_verified":True,"human_signoff":True,"risk":"low"}
    got=s.call("e5_p1_part3",scenario)
    expect.true(got["status"]=="ready","The complete controlled scenario should be ready.")
    expect.true(got["human_signoff_required"] is False,"Ready status should not add a redundant sign-off gate.")

@check("Failed evidence blocks the part", concept="prod.model_gateway", feedback="Unverified source evidence or missing human sign-off must block status and require review.")
def blocked(s):
    scenario={"quality":0.9,"coverage":0.9,"source_verified":False,"human_signoff":True,"risk":"low"}
    got=s.call("e5_p1_part3",scenario)
    expect.true(got["status"]=="blocked","Unverified evidence must block the result.")
    expect.true(got["human_signoff_required"] is True,"A blocked state requires human sign-off.")

@check("Evidence and limitations are explicit", category="quality", concept="prod.ai_reference_architecture", feedback="Evidence must name individual control states, and limitations must reject future-performance and investment-advice authority.")
def evidence(s):
    scenario={"quality":0.7,"coverage":0.9,"source_verified":True,"human_signoff":False,"risk":"medium"}
    got=s.call("e5_p1_part3",scenario)
    expect.true("quality=fail" in got["evidence"] and "human_signoff=fail" in got["evidence"],"Evidence should expose pass and fail states.")
    text=got["limitations"].lower()
    expect.true("future performance" in text and "investment recommendation" in text and len(text.split())>=20,"Limitations must reject unsupported authority.")

@check("The supplied scenario is not mutated", category="quality", concept="prod.model_gateway", feedback="Copy or read the scenario without changing or deleting supplied fields.")
def no_mutation(s):
    scenario={"quality":0.9,"coverage":0.9,"source_verified":True,"human_signoff":True,"risk":"low"}
    s.expect_no_mutation("e5_p1_part3",scenario)

@check("Hidden check: malformed state", hidden=True, category="edge", concept="prod.ai_reference_architecture", feedback="Hidden checks supply missing fields, non-finite numbers or unknown risk labels. Raise ValueError rather than coercing approval.")
def hidden_invalid(s):
    expect.raises(ValueError,s.fn("e5_p1_part3"),{"quality":float("nan"),"coverage":0.9,"source_verified":True,"human_signoff":True,"risk":"low"})
    expect.raises(ValueError,s.fn("e5_p1_part3"),{"quality":0.9,"coverage":0.9,"source_verified":True,"human_signoff":True,"risk":"unknown"})

@check("Hidden check: boolean type and sign-off", hidden=True, category="edge", concept="prod.model_gateway", feedback="Hidden checks distinguish real booleans from integers and require complete sign-off fields. Do not silently coerce 0 or 1.")
def hidden_types(s):
    expect.raises(ValueError,s.fn("e5_p1_part3"),{"quality":0.9,"coverage":0.9,"source_verified":1,"human_signoff":True,"risk":"low"})
