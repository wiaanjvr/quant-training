from qcheck import check, expect

P={"entity_id":"e-1","legal_name":"Northbridge plc","ticker":"NB","exchange":"LSE","lei":"LEI-NB",
   "facts":{"employees":400,"auditor":"Hale"},"source_id":"old-profile","updated_on":20260901}
I=dict(P,facts={"employees":420,"auditor":"Hale"},source_id="fy26",updated_on=20261201)
U={"previous":P,"incoming":I,"aliases":[],"as_of":20261205}

@check("LEI resolves an issuer update", concept="ai.entity_resolution")
def lei(s):
    got=s.call("assess_e6_3",U)
    expect.equal(got["resolved_by"],"lei",what="resolved_by")
    expect.equal(got["entity_id"],"e-1",what="entity_id")

@check("Only changed facts enter the change record", category="edge", concept="ai.change_detection")
def change(s):
    got=s.call("assess_e6_3",U)
    expect.equal(got["changed_facts"],{"employees":420},what="changed_facts")
    expect.equal(got["unchanged_facts"],["auditor"],what="unchanged_facts")

@check("Ticker and exchange form a secondary match", concept="ai.entity_resolution")
def ticker(s):
    got=s.call("assess_e6_3",dict(U,incoming=dict(I,lei="")))
    expect.equal(got["resolved_by"],"ticker_exchange",what="resolved_by")

@check("A different issuer is a conflict, not a merge", category="edge", concept="ai.entity_resolution")
def conflict(s):
    incoming=dict(I,entity_id="e-2",lei="LEI-X",ticker="OTHER",exchange="LSE")
    got=s.call("assess_e6_3",dict(U,incoming=incoming))
    expect.equal(got["profile_status"],"conflict",what="profile_status")
    expect.equal(got["changed_facts"],{},what="changed_facts")

@check("Future company information is blocked", category="edge", concept="ai.change_detection")
def future(s):
    expect.equal(s.call("assess_e6_3",dict(U,incoming=dict(I,updated_on=20261206)))["profile_status"],"blocked",what="profile_status")

@check("A reviewed alias needs a matching prior entity", concept="ai.company_profile")
def alias(s):
    incoming=dict(I,entity_id="new",ticker="NBRD",lei="",exchange="OTHER")
    got=s.call("assess_e6_3",dict(U,incoming=incoming,aliases=[{"alias_ticker":"NBRD","entity_id":"e-1"}]))
    expect.equal(got["resolved_by"],"alias_review",what="resolved_by")

@check("The prior profile is not mutated", category="quality", concept="ai.company_profile")
def immutable(s):
    u={"previous":dict(P,facts=dict(P["facts"])),"incoming":dict(I,facts=dict(I["facts"])),"aliases":[],"as_of":20261205}
    s.expect_no_mutation("assess_e6_3",u)

@check("Hidden", hidden=True, category="edge", concept="ai.entity_resolution",
       feedback="A ticker without the same exchange is not enough to merge issuers.")
def hidden_exchange(s):
    incoming=dict(I,lei="",exchange="NYSE",entity_id="x")
    got=s.call("assess_e6_3",dict(U,incoming=incoming))
    expect.equal(got["profile_status"],"conflict",what="profile_status")

@check("Hidden", hidden=True, category="quality", concept="ai.change_detection",
       feedback="Profile facts are a dictionary because named changes must be compared and attributable.")
def hidden_facts(s):
    expect.raises(ValueError,s.fn("assess_e6_3"),dict(U,incoming=dict(I,facts=[])))
