from qcheck import check, expect

@check("e1", concept="ai.news_pipeline")
def e1(s):
    expect.equal(s.var("expected"), 'Raise a source conflict', what="expected")

@check("e2", concept="ai.event_extraction")
def e2(s):
    expect.equal(s.var("control_value"), 6, what="control_value")

@check("e3", concept="ai.news_pipeline")
def e3(s):
    expect.equal(s.var("failure_case"), 'Two copies share a hash but report different affected companies', what="failure_case")
    expect.true(isinstance(s.var("observed"), str) and len(s.var("observed").strip()) >= 4, "Record an explicit safe outcome in observed.")

@check("e4", concept="ai.news_caveats")
def e4(s):
    expect.equal(s.var("authority"), "research_support", what="authority")
