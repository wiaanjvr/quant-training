from qcheck import check, expect

@check("The firm case follows the lesson mechanism", concept="llm.tool_definitions")
def primary(s):
    expect.equal(s.call("dispatch_tool", *("return_on_equity",{"net_income":12,"equity":80},["return_on_equity"])), {"status":"ok","result":0.15,"reason":None}, what="dispatch_tool primary result")

@check("The interface is callable", category="quality", concept="llm.tool_definitions")
def interface(s):
    expect.true(callable(s.fn("dispatch_tool")), "dispatch_tool must be callable")

@check("The same versioned input is deterministic", category="quality", concept="llm.tool_definitions")
def repeat(s):
    expect.equal(s.call("dispatch_tool", *("return_on_equity",{"net_income":12,"equity":80},["return_on_equity"])), s.call("dispatch_tool", *("return_on_equity",{"net_income":12,"equity":80},["return_on_equity"])), what="repeated run")

@check("Malformed outer input fails clearly", category="edge", concept="llm.tool_definitions")
def malformed(s):
    expect.raises(Exception, s.fn("dispatch_tool"), None)

@check("The result is reviewable data rather than model prose", category="quality", concept="llm.tool_definitions")
def reviewable(s):
    expect.true(isinstance(s.call("dispatch_tool", *("return_on_equity",{"net_income":12,"equity":80},["return_on_equity"])), dict), "Return a named dictionary contract.")

@check("Boundary case is explicit", category="edge", concept="llm.tool_definitions")
def boundary(s):
    result=s.call("dispatch_tool", *("return_on_equity",{"net_income":12,"equity":80},["return_on_equity"]))
    expect.true(isinstance(result,dict), "A valid boundary case must remain structured.")

@check("Hidden contract edge", hidden=True, category="edge", concept="llm.tool_definitions", feedback="Preserve strict validation and the named evidence boundary on valid boundary input.")
def hidden_edge(s):
    got=s.call("dispatch_tool", *("return_on_equity",{"net_income":12,"equity":80},["return_on_equity"]))
    expect.equal(got, {"status":"ok","result":0.15,"reason":None}, what="hidden contract result")
