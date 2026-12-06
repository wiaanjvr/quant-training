from qcheck import check, expect

S={"request":[{"field":"roe","operator":">=","value":0.12},{"field":"net_debt_equity","operator":"<=","value":1.0}],
   "allowed_fields":["roe","net_debt_equity"],"as_of":20261205,
   "companies":[{"id":"NB","as_of":20261201,"permitted":True,"roe":0.15,"net_debt_equity":0.6},
               {"id":"RD","as_of":20261201,"permitted":True,"roe":0.08,"net_debt_equity":0.5}]}

@check("Deterministic criteria produce membership", concept="ai.nl_to_screen")
def members(s):
    got=s.call("assess_e6_6",S)
    expect.equal(got["passed_ids"],["NB"],what="passed_ids")
    expect.equal(got["failed"],{"RD":["roe"]},what="failed")

@check("Explanations show the actual comparison", concept="ai.screen_explanations")
def explanations(s):
    text=" ".join(x["explanation"] for x in s.call("assess_e6_6",S)["explanations"])
    expect.true("roe 0.08 >= 0.12: fail" in text,"The failed comparison must be attributable.")

@check("An unknown field is rejected at the schema edge", category="edge", concept="ai.deterministic_core")
def field(s):
    req=[{"field":"buy_rating","operator":"==","value":True}]
    expect.raises(ValueError,s.fn("assess_e6_6"),dict(S,request=req))

@check("A stale or denied company is excluded", category="edge", concept="ai.deterministic_core")
def excluded(s):
    companies=[dict(S["companies"][0],id="future",as_of=20261206),dict(S["companies"][0],id="denied",permitted=False)]
    expect.equal(s.call("assess_e6_6",dict(S,companies=companies))["excluded_ids"],["denied","future"],what="excluded_ids")

@check("The inclusive operators observe their exact boundary", category="edge", concept="ai.nl_to_screen")
def boundary(s):
    companies=[dict(S["companies"][0],roe=.12,net_debt_equity=1.0)]
    expect.equal(s.call("assess_e6_6",dict(S,companies=companies))["passed_ids"],["NB"],what="passed_ids")

@check("Missing screened data is a contract error", category="edge", concept="ai.deterministic_core")
def missing(s):
    company={k:v for k,v in S["companies"][0].items() if k!="roe"}
    expect.raises(ValueError,s.fn("assess_e6_6"),dict(S,companies=[company]))

@check("Screen membership remains research only", category="quality", concept="ai.screen_explanations")
def authority(s):
    expect.true(s.call("assess_e6_6",S)["research_only"],"A screen narrows research, not advice.")

@check("The screen and universe are unchanged", category="quality", concept="ai.deterministic_core")
def immutable(s):
    screen=dict(S,request=[dict(x) for x in S["request"]],companies=[dict(x) for x in S["companies"]])
    s.expect_no_mutation("assess_e6_6",screen)

@check("Hidden", hidden=True, category="edge", concept="ai.nl_to_screen",
       feedback="The whitelist rejects an unknown operator even if Python could evaluate it.")
def hidden_operator(s):
    expect.raises(ValueError,s.fn("assess_e6_6"),dict(S,request=[{"field":"roe","operator":"~=","value":.1}]))

@check("Hidden", hidden=True, category="quality", concept="ai.screen_explanations",
       feedback="A failed explanation names the exact company value and criterion, not only the fact that a company failed.")
def hidden_explain(s):
    ex=s.call("assess_e6_6",S)["explanations"]
    expect.true(any("0.08" in x["explanation"] for x in ex),"The exact value must be reported.")
