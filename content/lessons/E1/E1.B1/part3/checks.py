from qcheck import check, expect

@check("Evidence and no authority approve research support", concept="ai.research_support_principle")
def primary(s):
    got=s.call("e1_boss_brief","support firm research",True,False)
    expect.true(got["approved"] and got["role"]=="research support","Evidence and no authority should approve research support.")

@check("Autonomous authority is refused", category="edge", concept="ai.research_support_principle")
def refused(s):
    got=s.call("e1_boss_brief","execute a trade",True,True)
    expect.true(not got["approved"],"Autonomous authority must make the result unapproved.")

@check("The policy limitation is explicit", category="quality", concept="ai.research_support_principle")
def limitation(s):
    got=s.call("e1_boss_brief","support research",True,False)
    expect.true("future" in got["limitations"].lower(),"The limitation must address future performance.")

@check("Hidden check", hidden=True, category="correctness", concept="ai.research_support_principle", feedback="Require evidence and no autonomous authority before approval; attach the limitation.")
def hidden_one(s):
    got=s.call("e1_boss_brief","summarise a filing",False,False)
    expect.true(not got["approved"],"No evidence means no approval.")

@check("Hidden edge check", hidden=True, category="edge", concept="ai.research_support_principle", feedback="Reject empty claims and invalid authority flags.")
def hidden_two(s):
    expect.raises(ValueError,s.fn("e1_boss_brief"),"",True,False)
