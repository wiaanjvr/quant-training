from qcheck import check, expect

@check("e1", concept="ai.transcript_analysis")
def e1(s):
    expect.equal(s.var("expected"), 'Label tone rather than a reported financial result', what="expected")

@check("e2", concept="ai.tone_vs_substance")
def e2(s):
    expect.equal(s.var("control_value"), 3, what="control_value")

@check("e3", concept="ai.transcript_analysis")
def e3(s):
    expect.equal(s.var("failure_case"), 'An earnings call speaker says the team is confident', what="failure_case")
    expect.true(isinstance(s.var("observed"), str) and len(s.var("observed").strip()) >= 4, "Record an explicit safe outcome in observed.")

@check("e4", concept="ai.meeting_minutes")
def e4(s):
    expect.equal(s.var("authority"), "research_support", what="authority")
