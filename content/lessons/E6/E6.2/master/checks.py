from qcheck import check, expect

P={"id":"a","scope":"company:NB","published_on":20261001,"permitted":True,"superseded":False,
   "text":"Revenue rose","claim_keys":["revenue"],"relevance":0.9}
Q={"question":"What changed?","as_of":20261205,"scope":"company:NB","passages":[P],"max_sources":2}

@check("An eligible archive passage is dated and cited", concept="ai.research_assistant")
def answer(s):
    got=s.call("assess_e6_2",Q)
    expect.equal(got["answer_ids"],["a"],what="answer_ids")
    expect.equal(got["citations"][0]["published_on"],20261001,what="published_on")

@check("Permission and scope filter before relevance", category="edge", concept="ai.source_attribution")
def access(s):
    passages=[dict(P,id="private",permitted=False,relevance=1.0),dict(P,id="other",scope="company:ZZ",relevance=1.0),P]
    expect.equal(s.call("assess_e6_2",dict(Q,passages=passages))["answer_ids"],["a"],what="answer_ids")

@check("Future and superseded evidence is excluded", category="edge", concept="ai.research_assistant")
def temporal(s):
    passages=[dict(P,id="future",published_on=20270101),dict(P,id="old",superseded=True)]
    got=s.call("assess_e6_2",dict(Q,passages=passages))
    expect.true(got["abstained"],"No current source remains.")

@check("Source count and relevance ordering are deterministic", category="numerical", concept="ai.analyst_workflows")
def ranking(s):
    passages=[dict(P,id="b",relevance=.8),dict(P,id="a",relevance=.9),dict(P,id="c",relevance=.9)]
    got=s.call("assess_e6_2",dict(Q,passages=passages,max_sources=2))
    expect.equal(got["answer_ids"],["a","c"],what="answer_ids")

@check("Abstention says why evidence is unavailable", category="edge", concept="ai.source_attribution")
def abstain(s):
    got=s.call("assess_e6_2",dict(Q,passages=[dict(P,permitted=False)]))
    expect.true(got["abstained"],"No answer should be generated.")
    expect.true("no permitted" in got["reason"],"The reason must be explicit.")

@check("Distinct claim keys are preserved", concept="ai.analyst_workflows")
def keys(s):
    p=dict(P,claim_keys=["revenue","guidance"]); got=s.call("assess_e6_2",dict(Q,passages=[p]))
    expect.equal(got["claim_keys"],["guidance","revenue"],what="claim_keys")

@check("The archive query is unchanged", category="quality", concept="ai.research_assistant")
def immutable(s):
    q=dict(Q,passages=[dict(P)]); s.expect_no_mutation("assess_e6_2",q)

@check("Hidden", hidden=True, category="edge", concept="ai.source_attribution",
       feedback="A passage exactly at the as-of date is available, while the next day is future evidence.")
def hidden_asof(s):
    expect.equal(s.call("assess_e6_2",dict(Q,passages=[dict(P,published_on=20261205)]))["answer_ids"],["a"],what="answer_ids")

@check("Hidden", hidden=True, category="quality", concept="ai.research_assistant",
       feedback="Max source count is a positive integer; zero cannot mean an answer assembled from invisible evidence.")
def hidden_limit(s):
    expect.raises(ValueError,s.fn("assess_e6_2"),dict(Q,max_sources=0))
