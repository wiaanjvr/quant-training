from qcheck import check, expect

@check("The firm case follows the lesson mechanism", concept="llm.tool_definitions")
def primary(s):
    expect.equal(s.call("audit_tool_plan", *([{"name":"delete_file","arguments":{}}],2)), {"events":[{"status":"denied","result":None,"reason":"tool_not_allowed"}],"called":1,"truncated":False,"state_changes":0,"denied":1,"permission_model":"read_only","limitations":"tool success proves the arithmetic call, not the truth or use of the source values"}, what="audit_tool_plan primary result")

@check("The interface is callable", category="quality", concept="llm.tool_definitions")
def interface(s):
    expect.true(callable(s.fn("audit_tool_plan")), "audit_tool_plan must be callable")

@check("The same versioned input is deterministic", category="quality", concept="llm.tool_definitions")
def repeat(s):
    expect.equal(s.call("audit_tool_plan", *([{"name":"delete_file","arguments":{}}],2)), s.call("audit_tool_plan", *([{"name":"delete_file","arguments":{}}],2)), what="repeated run")

@check("Malformed outer input fails clearly", category="edge", concept="llm.tool_definitions")
def malformed(s):
    expect.raises(Exception, s.fn("audit_tool_plan"), None)

@check("The result is reviewable data rather than model prose", category="quality", concept="llm.tool_definitions")
def reviewable(s):
    expect.true(isinstance(s.call("audit_tool_plan", *([{"name":"delete_file","arguments":{}}],2)), dict), "Return a named dictionary contract.")

@check("Boundary case is explicit", category="edge", concept="llm.tool_definitions")
def boundary(s):
    result=s.call("audit_tool_plan", *([{"name":"delete_file","arguments":{}}],2))
    expect.true(isinstance(result,dict), "A valid boundary case must remain structured.")

@check("Hidden contract edge", hidden=True, category="edge", concept="llm.tool_definitions", feedback="Preserve strict validation and the named evidence boundary on valid boundary input.")
def hidden_edge(s):
    got=s.call("audit_tool_plan", *([{"name":"delete_file","arguments":{}}],2))
    expect.equal(got, {"events":[{"status":"denied","result":None,"reason":"tool_not_allowed"}],"called":1,"truncated":False,"state_changes":0,"denied":1,"permission_model":"read_only","limitations":"tool success proves the arithmetic call, not the truth or use of the source values"}, what="hidden contract result")

@check("Hidden audit interpretation", hidden=True, category="quality", concept="llm.tool_definitions", feedback="Keep the operational limitation explicit rather than presenting an engineering result as authority.")
def hidden_limit(s):
    got=s.call("audit_tool_plan", *([{"name":"delete_file","arguments":{}}],2))
    expect.true(isinstance(got,dict) and "limitations" in got, "The audit result needs an explicit limitations field.")
