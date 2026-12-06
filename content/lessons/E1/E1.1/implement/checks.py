from qcheck import check, expect

@check("The named firm case is computed correctly", concept="ai.landscape")
def primary(s):
    expect.equal(s.call("classify_ai_mechanism", *("learned",)), {"family":"machine_learning","learns_from_examples":True,"generates_new_data":False,"authority":"research_support"}, what="documented firm result")

@check("A second boundary case preserves the mechanism", category="edge", concept="ai.landscape")
def boundary(s):
    expect.equal(s.call("classify_ai_mechanism", *("generative",)), {"family":"generative_model","learns_from_examples":True,"generates_new_data":True,"authority":"research_support"}, what="documented boundary case")

@check("The interface is present and callable", category="quality", concept="ai.landscape")
def callable_interface(s):
    expect.true(callable(s.fn("classify_ai_mechanism")), "classify_ai_mechanism must be a callable interface.")

@check("Malformed input is rejected rather than guessed", category="edge", concept="ai.landscape")
def invalid(s):
    expect.raises(Exception, s.fn("classify_ai_mechanism"), None)

@check("Reruns of the same input are deterministic", category="quality", concept="ai.landscape")
def deterministic(s):
    expect.equal(s.call("classify_ai_mechanism", *("learned",)), s.call("classify_ai_mechanism", *("learned",)), what="repeat call")

@check("Hidden boundary audit", hidden=True, category="edge", concept="ai.landscape", feedback="Check the interface at a valid boundary while preserving units, authority and the named failure rule.")
def hidden_boundary(s):
    result=s.call("classify_ai_mechanism", *("generative",))
    expect.equal(result, {"family":"generative_model","learns_from_examples":True,"generates_new_data":True,"authority":"research_support"}, what="hidden boundary")
