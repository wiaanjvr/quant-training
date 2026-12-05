from qcheck import check, expect

@check("A cost and latency budget is complete", concept="llm.token_costs")
def primary(s):
    got=s.call("e2_boss_budget",100,0.25,30.0,800.0,1000.0)
    expect.close(got["total_cost"],25.0,kind="numerical",what="total_cost")
    expect.true(got["within_cost_budget"] and got["within_latency_budget"],"Both budgets should be within their ceilings.")

@check("Negative budget values are rejected", category="edge", concept="llm.token_costs")
def invalid(s):
    expect.raises(ValueError,s.fn("e2_boss_budget"),100,-0.25,30.0,800.0,1000.0)

@check("Over-budget work is reported", category="quality", concept="llm.latency_budget")
def over(s):
    got=s.call("e2_boss_budget",100,0.25,20.0,1200.0,1000.0)
    expect.true(not got["within_cost_budget"] or not got["within_latency_budget"],"A breached ceiling must be reported.")

@check("Hidden check", hidden=True, category="correctness", concept="llm.token_costs", feedback="Multiply document count by per-document cost and compare both budgets.")
def hidden_one(s):
    got=s.call("e2_boss_budget",40,0.5,20.0,900.0,1000.0)
    expect.close(got["total_cost"],20.0,kind="numerical",what="total_cost")

@check("Hidden edge check", hidden=True, category="edge", concept="llm.latency_budget", feedback="Reject negative dimensions and report a latency breach.")
def hidden_two(s):
    got=s.call("e2_boss_budget",10,0.1,20.0,1500.0,1000.0)
    expect.true(not got["within_latency_budget"],"The latency ceiling is breached.")
