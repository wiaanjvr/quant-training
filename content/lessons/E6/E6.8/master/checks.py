from qcheck import check, expect

R={"client_id":"c-1","period":"2026-Q3","currency":"GBP",
   "computed_facts":[{"client_id":"c-1","metric":"return","value":0.04,"period":"2026-Q3","currency":"GBP"},
                    {"client_id":"c-1","metric":"fees","value":-0.003,"period":"2026-Q3","currency":"GBP"}],
   "phrase_candidates":[{"text":"Positive equity contribution was partly offset by fees.","balanced":True}],
   "permitted_client_ids":["c-1"],"required_disclosure":"Past performance is not a guarantee of future results.","human_compliance_owner":"camille"}

@check("Computed facts form the commentary before prose", concept="ai.commentary_generation")
def computed(s):
    got=s.call("assess_e6_8",R)
    expect.true("return: 0.04 GBP" in got["commentary"],"The computed metric must be present.")
    expect.equal(got["included_metrics"],["return","fees"],what="included_metrics")

@check("A phrase containing a promise is blocked", category="edge", concept="ai.compliance_review")
def promise(s):
    phrases=[{"text":"This allocation will outperform next year.","balanced":True}]
    got=s.call("assess_e6_8",dict(R,phrase_candidates=phrases))
    expect.equal(got["blocked_phrases"],[phrases[0]["text"]],what="blocked_phrases")

@check("Cross-client facts are a privacy failure", category="edge", concept="ai.personalisation_privacy")
def privacy(s):
    facts=R["computed_facts"]+[{"client_id":"c-2","metric":"cash","value":1e6,"period":"2026-Q3","currency":"GBP"}]
    got=s.call("assess_e6_8",dict(R,computed_facts=facts))
    expect.equal(got["privacy_failures"],["cash"],what="privacy_failures")

@check("Period and currency mismatches do not enter client output", category="edge", concept="ai.commentary_generation")
def scope(s):
    facts=[dict(R["computed_facts"][0],currency="EUR")]
    expect.equal(s.call("assess_e6_8",dict(R,computed_facts=facts))["included_metrics"],[],what="included_metrics")

@check("Unbalanced phrasing requires compliance review", category="quality", concept="ai.compliance_review")
def balanced(s):
    got=s.call("assess_e6_8",dict(R,phrase_candidates=[{"text":"Equities were excellent.","balanced":False}]))
    expect.true(got["compliance_required"],"Unbalanced prose is not automatically released.")

@check("The required disclosure is preserved verbatim", concept="ai.compliance_review")
def disclosure(s):
    expect.equal(s.call("assess_e6_8",R)["disclosure"],R["required_disclosure"],what="disclosure")

@check("The report remains a draft for a named reviewer", category="quality", concept="ai.personalisation_privacy")
def owner(s):
    got=s.call("assess_e6_8",dict(R,human_compliance_owner=None))
    expect.true(got["compliance_required"],"A named compliance owner is required.")
    expect.true(got["research_support_only"],"The draft is not autonomous advice.")

@check("Hidden", hidden=True, category="edge", concept="ai.personalisation_privacy",
       feedback="The client id must be in the permission list as well as match each included fact.")
def hidden_permission(s):
    got=s.call("assess_e6_8",dict(R,permitted_client_ids=[]))
    expect.equal(got["privacy_failures"],["fees","return"],what="privacy_failures")

@check("Hidden", hidden=True, category="quality", concept="ai.compliance_review",
       feedback="Every candidate phrase has a boolean balanced flag; the model cannot author a new flag.")
def hidden_phrase(s):
    expect.raises(ValueError,s.fn("assess_e6_8"),dict(R,phrase_candidates=[{"text":"okay"}]))
