from qcheck import check, expect

@check("The firm case follows the lesson mechanism", concept="llm.tool_definitions")
def primary(s):
    expect.equal(s.call("run_tool_loop", *([{"name":"return_on_equity","arguments":{"net_income":12,"equity":80}}],["return_on_equity"],3)), {"events":[{"status":"ok","result":0.15,"reason":None}],"called":1,"truncated":False,"state_changes":0}, what="run_tool_loop primary result")

@check("The interface is callable", category="quality", concept="llm.tool_definitions")
def interface(s):
    expect.true(callable(s.fn("run_tool_loop")), "run_tool_loop must be callable")

@check("The same versioned input is deterministic", category="quality", concept="llm.tool_definitions")
def repeat(s):
    expect.equal(s.call("run_tool_loop", *([{"name":"return_on_equity","arguments":{"net_income":12,"equity":80}}],["return_on_equity"],3)), s.call("run_tool_loop", *([{"name":"return_on_equity","arguments":{"net_income":12,"equity":80}}],["return_on_equity"],3)), what="repeated run")

@check("Malformed outer input fails clearly", category="edge", concept="llm.tool_definitions")
def malformed(s):
    expect.raises(Exception, s.fn("run_tool_loop"), None)

@check("The result is reviewable data rather than model prose", category="quality", concept="llm.tool_definitions")
def reviewable(s):
    expect.true(isinstance(s.call("run_tool_loop", *([{"name":"return_on_equity","arguments":{"net_income":12,"equity":80}}],["return_on_equity"],3)), dict), "Return a named dictionary contract.")

@check("Boundary case is explicit", category="edge", concept="llm.tool_definitions")
def boundary(s):
    result=s.call("run_tool_loop", *([{"name":"return_on_equity","arguments":{"net_income":12,"equity":80}}],["return_on_equity"],3))
    expect.true(isinstance(result,dict), "A valid boundary case must remain structured.")

@check("Hidden contract edge", hidden=True, category="edge", concept="llm.tool_definitions", feedback="Preserve strict validation and the named evidence boundary on valid boundary input.")
def hidden_edge(s):
    got=s.call("run_tool_loop", *([{"name":"return_on_equity","arguments":{"net_income":12,"equity":80}}],["return_on_equity"],3))
    expect.equal(got, {"events":[{"status":"ok","result":0.15,"reason":None}],"called":1,"truncated":False,"state_changes":0}, what="hidden contract result")
