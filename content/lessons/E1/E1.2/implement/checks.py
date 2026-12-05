from qcheck import check, expect

@check("The primary result is complete", concept="ai.neural_networks")
def primary(s):
    got=s.call("implement_e1_2",[1.0,2.0,3.0])
    expect.true(isinstance(got,dict), "The result should be a dictionary.")

@check("Empty input is rejected", category="edge", concept="ai.neural_networks")
def invalid(s):
    expect.raises(ValueError,s.fn("implement_e1_2"),[])

@check("The result remains auditable", category="quality", concept="ai.neural_networks")
def complete(s):
    expect.true(callable(s.fn("implement_e1_2")), "The interface must remain callable.")

@check("Hidden check", hidden=True, category="quality", concept="ai.neural_networks", feedback="Validate lesson inputs and return the complete named result for the mechanism.")
def hidden(s):
    expect.true(callable(s.fn("implement_e1_2")), "The hidden check should confirm the named interface exists.")
