from qcheck import check, expect

@check("A batch is approved only with enough eligible records", concept="prod.claim_verification", feedback="Eligibility requires quality, coverage and a non-high risk; three eligible records are needed for approval.")
def batch_status(s):
    records = [{"quality":0.9,"coverage":0.9,"risk":"low"}, {"quality":0.85,"coverage":0.85,"risk":"medium"}, {"quality":0.95,"coverage":0.82,"risk":"low"}]
    got = s.call("apply_e5_5", records)
    expect.equal(got["eligible_count"], 3, what="eligible_count")
    expect.equal(got["blocked_count"], 0, what="blocked_count")
    expect.true(got["status"] == "approved", "Three eligible records give approved status.")

@check("Blocked records remain visible", concept="prod.numeric_verification", feedback="Low coverage or low quality must increase blocked_count rather than being silently removed.")
def blocked(s):
    records = [{"quality":0.9,"coverage":0.7,"risk":"low"}, {"quality":0.95,"coverage":0.9,"risk":"low"}]
    got = s.call("apply_e5_5", records, minimum_coverage=0.8)
    expect.equal(got["eligible_count"], 1, what="eligible_count")
    expect.equal(got["blocked_count"], 1, what="blocked_count")

@check("High risk forces manual review", category="edge", concept="prod.uncertainty_communication", feedback="A high-risk record prevents automatic approval even when other records pass.")
def high_risk(s):
    records = [{"quality":0.9,"coverage":0.9,"risk":"low"}, {"quality":0.9,"coverage":0.9,"risk":"low"}, {"quality":0.9,"coverage":0.9,"risk":"high"}]
    got = s.call("apply_e5_5", records)
    expect.true(got["status"] == "manual_review", "High risk forces manual_review.")

@check("The limitations are explicit", category="quality", concept="prod.claim_verification", feedback="The limitations should say what the supplied records do not establish and contain no investment promise.")
def limitations(s):
    got = s.call("apply_e5_5", [{"quality":0.9,"coverage":0.9,"risk":"low"}])
    expect.true(isinstance(got["limitations"], str) and len(got["limitations"]) >= 20, "limitations must be explicit prose.")

@check("Malformed records are rejected", category="edge", concept="prod.numeric_verification", feedback="Missing fields, invalid ranges and unknown risk values must raise ValueError before a status is returned.")
def malformed(s):
    expect.raises(ValueError, s.fn("apply_e5_5"), [{"quality":0.9}])
    expect.raises(ValueError, s.fn("apply_e5_5"), [{"quality":float("nan"),"coverage":0.9,"risk":"low"}])
    expect.raises(ValueError, s.fn("apply_e5_5"), [{"quality":0.9,"coverage":0.9,"risk":"unknown"}])
