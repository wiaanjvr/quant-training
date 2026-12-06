from qcheck import check, expect

@check("e1", concept="ai.commentary_generation")
def e1(s):
    expect.equal(s.var("expected"), 'Remove the cross-client fact and require compliance review', what="expected")

@check("e2", concept="ai.compliance_review")
def e2(s):
    expect.equal(s.var("control_value"), 1, what="control_value")

@check("e3", concept="ai.commentary_generation")
def e3(s):
    expect.equal(s.var("failure_case"), 'A personalised draft includes a holding from another family', what="failure_case")
    expect.true(isinstance(s.var("observed"), str) and len(s.var("observed").strip()) >= 4, "Record an explicit safe outcome in observed.")

@check("e4", concept="ai.personalisation_privacy")
def e4(s):
    expect.equal(s.var("authority"), "research_support", what="authority")
