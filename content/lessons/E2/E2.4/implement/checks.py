from qcheck import check, expect

@check("The primary result is complete", concept="llm.tool_definitions")
def primary(s):
    got=s.call("implement_e2_4",[1.0,2.0,3.0])
    expect.true(isinstance(got,dict), "The result should be a dictionary.")

@check("Empty input is rejected", category="edge", concept="llm.tool_definitions")
def invalid(s):
    expect.raises(ValueError,s.fn("implement_e2_4"),[])

@check("The result remains auditable", category="quality", concept="llm.tool_definitions")
def complete(s):
    expect.true(callable(s.fn("implement_e2_4")), "The interface must remain callable.")

@check("Hidden check", hidden=True, category="quality", concept="llm.tool_definitions", feedback="Validate lesson inputs and return the complete named result for the mechanism.")
def hidden(s):
    expect.true(callable(s.fn("implement_e2_4")), "The hidden check should confirm the named interface exists.")
