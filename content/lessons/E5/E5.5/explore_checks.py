from qcheck import check, expect

@check("e1", concept="prod.claim_verification")
def e1(s):
    value = s.var("scenario")
    expect.true(isinstance(value, str) and len(value.strip()) >= 12, "Set scenario to a specific production case of at least 12 characters.")

@check("e2", concept="prod.numeric_verification")
def e2(s):
    value = s.var("measurement")
    expect.true(isinstance(value, (int, float)) and not isinstance(value, bool) and 0.0 < float(value) <= 1.0, "Set measurement to a finite value greater than zero and no larger than one.")

@check("e3", concept="prod.uncertainty_communication")
def e3(s):
    value = s.var("human_approval")
    expect.true(isinstance(value, bool), "Set human_approval explicitly to True or False.")

@check("e4", concept="prod.claim_verification")
def e4(s):
    value = s.var("limitations")
    expect.true(isinstance(value, str) and len(value.split()) >= 12, "Write at least 12 words describing what the result does not establish.")
