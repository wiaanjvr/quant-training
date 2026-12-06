from qcheck import check, expect

A={"id":"a1","hash":"h1","entity_id":"NB","headline":"Northbridge wins permit","published_hour":1000,
   "source_reliability":0.9,"materiality_score":0.8,"source_id":"wire-1"}
F={"articles":[A],"holdings":["NB"],"as_of_hour":1003,"max_age_hours":6,"source_threshold":0.7}

@check("A fresh, trusted holding event is a candidate only", concept="ai.news_pipeline")
def candidate(s):
    got=s.call("assess_e6_5",F)
    expect.equal(got["candidate_ids"],["a1"],what="candidate_ids")
    expect.true(got["events"][0]["not_a_signal"],"News is not an investment signal by default.")

@check("Exact wire duplicates are counted once", category="edge", concept="ai.news_pipeline")
def duplicate(s):
    got=s.call("assess_e6_5",dict(F,articles=[A,dict(A,id="copy")]))
    expect.equal(got["duplicates"],1,what="duplicates")
    expect.equal(len(got["events"]),1,what="events")

@check("A stale or weak source enters review", category="edge", concept="ai.news_caveats")
def review(s):
    got=s.call("assess_e6_5",dict(F,articles=[dict(A,published_hour=990),dict(A,id="weak",hash="h2",source_reliability=.5)]))
    expect.equal(got["review_ids"],["a1","weak"],what="review_ids")

@check("News outside current holdings is retained for review", concept="ai.event_extraction")
def holdings(s):
    got=s.call("assess_e6_5",dict(F,articles=[dict(A,entity_id="OTHER")]))
    expect.equal(got["review_ids"],["a1"],what="review_ids")

@check("Copies with inconsistent substance are conflicts", category="edge", concept="ai.entity_resolution")
def conflict(s):
    changed=dict(A,id="a2",headline="Northbridge loses permit")
    got=s.call("assess_e6_5",dict(F,articles=[A,changed]))
    expect.equal(got["source_conflicts"],["a2"],what="source_conflicts")

@check("Triage counts agree with event states", category="quality", concept="ai.news_caveats")
def summary(s):
    got=s.call("assess_e6_5",dict(F,articles=[A,dict(A,id="review",hash="h2",source_reliability=.2)]))
    expect.equal(got["triage_summary"],{"candidate":1,"review":1,"conflicts":0},what="triage_summary")

@check("The feed is not changed", category="quality", concept="ai.news_pipeline")
def immutable(s):
    f=dict(F,articles=[dict(A)],holdings=list(F["holdings"])); s.expect_no_mutation("assess_e6_5",f)

@check("Hidden", hidden=True, category="edge", concept="ai.news_caveats",
       feedback="A future-dated story creates a negative age and needs review rather than a special high-priority signal.")
def hidden_future(s):
    got=s.call("assess_e6_5",dict(F,articles=[dict(A,published_hour=1004)]))
    expect.equal(got["review_ids"],[],what="review_ids")

@check("Hidden", hidden=True, category="quality", concept="ai.event_extraction",
       feedback="The article must retain a source id and immutable hash; malformed story records cannot enter triage.")
def hidden_contract(s):
    expect.raises(ValueError,s.fn("assess_e6_5"),dict(F,articles=[{"id":"x"}]))
