from qcheck import check, expect

@check("Attention weights sum to one", concept="ai.attention")
def primary(s):
    got=s.call("implement_e1_5",[1.0,2.0])
    expect.close(got["sum"],1.0,kind="numerical",what="sum")

@check("Empty scores are rejected", category="edge", concept="ai.attention")
def invalid(s):
    expect.raises(ValueError,s.fn("implement_e1_5"),[])

@check("The result remains auditable", category="quality", concept="ai.attention")
def complete(s):
    expect.true(callable(s.fn("implement_e1_5")), "The interface must remain callable.")

@check("Hidden check", hidden=True, category="correctness", concept="ai.attention", feedback="Normalise attention scores through softmax so the weights sum to one.")
def hidden(s):
    got=s.call("implement_e1_5",[0.0,0.0])
    expect.close(got["weights"][0],0.5,kind="numerical",what="weights[0]")
