from qcheck import check, expect

@check("A fully controlled scenario is ready", concept="prod.claim_verification", feedback="Ready requires quality and coverage of at least 0.8, verified source evidence, human sign-off and low risk.")
def ready(s):
    got = s.call("assess_e5_5", {"quality":0.9,"coverage":0.85,"source_verified":True,"human_signoff":True,"risk":"low"})
    expect.true(got["status"] == "ready", "The complete controlled scenario should be ready.")
    expect.true(got["human_signoff_required"] is False, "A ready scenario does not require another sign-off gate.")

@check("A missing or failed control blocks use", concept="prod.numeric_verification", feedback="Source verification or sign-off failures must change status to blocked and retain an explicit sign-off requirement.")
def blocked(s):
    got = s.call("assess_e5_5", {"quality":0.9,"coverage":0.9,"source_verified":False,"human_signoff":True,"risk":"low"})
    expect.true(got["status"] == "blocked", "Unverified source evidence must block readiness.")
    expect.true(got["human_signoff_required"] is True, "A blocked result requires human review.")

@check("Evidence names each check", category="quality", concept="prod.uncertainty_communication", feedback="Evidence should identify individual control outcomes, not replace them with a single confident sentence.")
def evidence(s):
    got = s.call("assess_e5_5", {"quality":0.7,"coverage":0.9,"source_verified":True,"human_signoff":False,"risk":"medium"})
    expect.true("quality=fail" in got["evidence"] and "source_verified=pass" in got["evidence"], "Evidence must show both pass and fail states.")

@check("Limitations reject unsupported authority", category="quality", concept="prod.claim_verification", feedback="Limitations must state that future performance and autonomous advice are not established and that a human owner remains necessary.")
def limitations(s):
    got = s.call("assess_e5_5", {"quality":0.9,"coverage":0.9,"source_verified":True,"human_signoff":True,"risk":"low"})
    text = got["limitations"].lower()
    expect.true("future performance" in text and "autonomous advice" in text and len(got["limitations"].split()) >= 20, "Limitations must cover the evidence boundary.")

@check("Missing fields are rejected", category="edge", concept="prod.numeric_verification", feedback="A complete five-field scenario is required; missing state must raise rather than default to approval.")
def missing(s):
    expect.raises(ValueError, s.fn("assess_e5_5"), {"quality":0.9,"coverage":0.9})

@check("Hidden check: non-finite quality and invalid risk", hidden=True, category="edge", concept="prod.numeric_verification", feedback="Hidden scenarios use non-finite or out-of-range values and unknown risk labels. Validate every field before readiness.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn("assess_e5_5"), {"quality":float("inf"),"coverage":0.9,"source_verified":True,"human_signoff":True,"risk":"low"})
    expect.raises(ValueError, s.fn("assess_e5_5"), {"quality":0.9,"coverage":0.9,"source_verified":True,"human_signoff":True,"risk":"unknown"})

@check("Hidden check: mixed boolean types", hidden=True, category="edge", concept="prod.uncertainty_communication", feedback="Booleans must be real bool values, not 0 or 1; hidden checks distinguish approval from integer coercion.")
def hidden_types(s):
    expect.raises(ValueError, s.fn("assess_e5_5"), {"quality":0.9,"coverage":0.9,"source_verified":1,"human_signoff":True,"risk":"low"})
