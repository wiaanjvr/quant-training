from qcheck import check, expect

CALL={"tool":"operating_margin","units":"GBP_m","source_id":"northbridge-fs-26",
      "args":{"operating_profit_m":12.0,"revenue_m":48.0},"operation_allowed":True}

@check("A typed tool computes an attributable ratio", concept="agent.pydantic_ai")
def ratio(s):
    got=s.call("analyze_e4_2_master",CALL)
    expect.close(got["result"],0.25,kind="closed_form",what="result")
    expect.equal(got["source_id"],"northbridge-fs-26",what="source_id")

@check("The second registered ratio uses its own schema", concept="agent.tool_design")
def debt(s):
    call=dict(CALL,tool="debt_to_equity",args={"net_debt_m":30.0,"equity_m":60.0})
    expect.close(s.call("analyze_e4_2_master",call)["result"],0.5,kind="closed_form",what="result")

@check("A unit mismatch blocks before arithmetic", category="edge", concept="agent.tool_design")
def units(s):
    got=s.call("analyze_e4_2_master",dict(CALL,units="GBP_k"))
    expect.equal(got["status"],"blocked",what="status")

@check("Unknown or extra arguments are rejected", category="edge", concept="agent.pydantic_ai")
def schema(s):
    got=s.call("analyze_e4_2_master",dict(CALL,args=dict(CALL["args"],currency="GBP")))
    expect.equal(got["status"],"blocked",what="status")

@check("A zero denominator does not create a misleading ratio", category="edge", concept="agent.tool_design")
def zero(s):
    got=s.call("analyze_e4_2_master",dict(CALL,args={"operating_profit_m":12.0,"revenue_m":0.0}))
    expect.equal(got["reason"],"zero denominator",what="reason")

@check("Permission failure is independent of valid JSON", category="edge", concept="agent.testing_agents")
def denied(s):
    expect.equal(s.call("analyze_e4_2_master",dict(CALL,operation_allowed=False))["status"],"blocked",what="status")

@check("The caller invocation is unchanged", category="quality", concept="agent.testing_agents")
def immutable(s):
    call={"tool":"operating_margin","units":"GBP_m","source_id":"x","args":{"operating_profit_m":1.0,"revenue_m":2.0},"operation_allowed":True}
    s.expect_no_mutation("analyze_e4_2_master",call)

@check("Hidden", hidden=True, category="edge", concept="agent.pydantic_ai",
       feedback="Typed agents distinguish booleans and non-finite values from valid financial numbers.")
def hidden_numbers(s):
    expect.raises(ValueError,s.fn("analyze_e4_2_master"),dict(CALL,args={"operating_profit_m":True,"revenue_m":48.0}))
    expect.raises(ValueError,s.fn("analyze_e4_2_master"),dict(CALL,args={"operating_profit_m":float("nan"),"revenue_m":48.0}))

@check("Hidden", hidden=True, category="quality", concept="agent.testing_agents",
       feedback="A registered tool, exact field set, units and dependency permission all belong to the test double contract.")
def hidden_tool(s):
    got=s.call("analyze_e4_2_master",dict(CALL,tool="email_client"))
    expect.equal(got["status"],"blocked",what="status")
