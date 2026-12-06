from qcheck import check, expect

REQ={"actor_role":"analyst","tool":"retrieve","purpose":"research","client_id":"family-1",
     "permitted_roles":["analyst"],"permitted_clients":["family-1"],"text":"The filing reports lower margin.",
     "approval_token":None,"approval_owner":None}

@check("A scoped research action is allowed as research support", concept="agent.guardrails")
def research(s):
    got=s.call("analyze_e4_7_master",REQ)
    expect.true(got["allowed"],"The scoped retrieval should pass.")
    expect.equal(got["authority"],"research_support",what="authority")

@check("A role denial cannot be approved by prose", category="edge", concept="agent.guardrails")
def role(s):
    req=dict(REQ,permitted_roles=[])
    expect.true(not s.call("analyze_e4_7_master",req)["allowed"],"Actor role is a hard boundary.")

@check("External communication requires approval", category="edge", concept="agent.approval_gates")
def communication(s):
    req=dict(REQ,tool="send_client_message")
    got=s.call("analyze_e4_7_master",req)
    expect.true(got["approval_required"],"Communication is consequential.")
    expect.true(not got["allowed"],"No token means no action.")

@check("A named owner and token approve a permitted action", concept="agent.approval_gates")
def approved(s):
    req=dict(REQ,tool="send_client_message",approval_token="tok-4",approval_owner="camille")
    expect.true(s.call("analyze_e4_7_master",req)["allowed"],"A named approval can release the scoped action.")

@check("Promotional or suitability wording crosses the advice boundary", category="edge", concept="agent.advice_boundary")
def advice(s):
    req=dict(REQ,text="This is suitable for you. Buy now.")
    got=s.call("analyze_e4_7_master",req)
    expect.true(not got["allowed"],"Research text cannot become advice.")
    expect.equal(got["authority"],"none",what="authority")

@check("A different client's data is blocked", category="edge", concept="agent.guardrails")
def client_scope(s):
    req=dict(REQ,client_id="family-2")
    expect.true(not s.call("analyze_e4_7_master",req)["allowed"],"Cross-client scope fails.")

@check("The request remains unchanged", category="quality", concept="agent.approval_gates")
def immutable(s):
    req=dict(REQ); s.expect_no_mutation("analyze_e4_7_master",req)

@check("Hidden", hidden=True, category="edge", concept="agent.advice_boundary",
       feedback="Documented advice and named approval are both required; an approval token alone cannot widen purpose.")
def hidden_documented(s):
    req=dict(REQ,text="place order",purpose="documented_advice",approval_token="x",approval_owner="camille")
    expect.true(s.call("analyze_e4_7_master",req)["allowed"],"A complete approval path can release the action.")

@check("Hidden", hidden=True, category="quality", concept="agent.guardrails",
       feedback="Permission lists and identity fields must remain typed; malformed empty actor or client data fails closed.")
def hidden_contract(s):
    expect.raises(ValueError,s.fn("analyze_e4_7_master"),dict(REQ,actor_role=""))
