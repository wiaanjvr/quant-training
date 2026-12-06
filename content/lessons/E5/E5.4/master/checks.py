from qcheck import check, expect

C={"id":"long-1","slice":"long_document","passed":True,"critical":True,"source_verified":True,
   "feedback_id":None,"privacy_reviewed":True}
E={"cases":[C,dict(C,id="short-1",slice="short_note",critical=False)],"baseline_rate":0.85,
   "minimum_slice_rate":0.9,"critical_slices":["long_document"],"online_sampled":[]}

@check("A complete slice-level gate releases", concept="prod.online_evals")
def release(s):
    got=s.call("assess_e5_4",E)
    expect.true(got["release"],"All fixture and slice gates pass.")
    expect.close(got["regression"],0.15,kind="numerical",what="regression")

@check("A hidden weak slice is not averaged away", category="edge", concept="prod.eval_ci")
def weak_slice(s):
    cases=[C,dict(C,id="long-2",passed=False),dict(C,id="short-1",slice="short_note")]
    got=s.call("assess_e5_4",dict(E,cases=cases))
    expect.true(not got["release"],"A 0.5 long-document slice blocks.")
    expect.true("long_document" in got["slice_rates"],"Rates must be grouped by slice.")

@check("Every critical failure remains visible", category="edge", concept="prod.eval_ci")
def critical(s):
    got=s.call("assess_e5_4",dict(E,cases=[dict(C,passed=False)]))
    expect.equal(got["critical_failures"],["long-1"],what="critical_failures")

@check("Online samples require privacy review", category="edge", concept="prod.feedback_loops")
def privacy(s):
    case=dict(C,privacy_reviewed=False)
    got=s.call("assess_e5_4",dict(E,cases=[case],online_sampled=["long-1"]))
    expect.equal(got["privacy_failures"],["long-1"],what="privacy_failures")

@check("Reviewed feedback becomes a named fixture", concept="prod.feedback_loops")
def feedback(s):
    case=dict(C,feedback_id="ticket-2")
    expect.equal(s.call("assess_e5_4",dict(E,cases=[case]))["new_fixture_ids"],["long-1"],what="new_fixture_ids")

@check("Unverified sources fail the critical evidence gate", category="edge", concept="prod.eval_ci")
def source(s):
    got=s.call("assess_e5_4",dict(E,cases=[dict(C,source_verified=False)]))
    expect.true(not got["release"],"Unverified sources cannot release.")

@check("The evaluation set is not mutated", category="quality", concept="prod.online_evals")
def immutable(s):
    evaluation=dict(E,cases=[dict(C)])
    s.expect_no_mutation("assess_e5_4",evaluation)

@check("Hidden", hidden=True, category="edge", concept="prod.eval_ci",
       feedback="The overall threshold and the minimum slice threshold are different gates; both must pass.")
def hidden_threshold(s):
    cases=[dict(C,id=f"pass-{i}") for i in range(9)]+[dict(C,id="fail",passed=False)]
    got=s.call("assess_e5_4",dict(E,cases=cases,minimum_slice_rate=0.95))
    expect.true(not got["release"],"A weak slice blocks at 0.9.")

@check("Hidden", hidden=True, category="quality", concept="prod.feedback_loops",
       feedback="Duplicate case ids invalidate a regression comparison and must not be counted twice.")
def hidden_ids(s):
    expect.raises(ValueError,s.fn("assess_e5_4"),dict(E,cases=[C,C]))
