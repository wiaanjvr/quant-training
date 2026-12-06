from qcheck import check, expect

@check("The named firm case is computed correctly", concept="ai.landscape")
def primary(s):
    expect.equal(s.call("inventory_ai_vendor", *([{"name":"Fee flag","mechanism":"rules","baseline":"manual"}],)), {"systems":[{"name":"Fee flag","family":"artificial_intelligence","learns_from_examples":False,"generates_new_data":False,"authority":"research_support","baseline":"manual"}],"decision_rule":"compare measured task value with baseline; keep human authority"}, what="documented firm result")

@check("A second boundary case preserves the mechanism", category="edge", concept="ai.landscape")
def boundary(s):
    expect.equal(s.call("inventory_ai_vendor", *([{"name":"Fee flag","mechanism":"rules","baseline":"manual"}],)), {"systems":[{"name":"Fee flag","family":"artificial_intelligence","learns_from_examples":False,"generates_new_data":False,"authority":"research_support","baseline":"manual"}],"decision_rule":"compare measured task value with baseline; keep human authority"}, what="documented boundary case")

@check("The interface is present and callable", category="quality", concept="ai.landscape")
def callable_interface(s):
    expect.true(callable(s.fn("inventory_ai_vendor")), "inventory_ai_vendor must be a callable interface.")

@check("Malformed input is rejected rather than guessed", category="edge", concept="ai.landscape")
def invalid(s):
    expect.raises(Exception, s.fn("inventory_ai_vendor"), None)

@check("Reruns of the same input are deterministic", category="quality", concept="ai.landscape")
def deterministic(s):
    expect.equal(s.call("inventory_ai_vendor", *([{"name":"Fee flag","mechanism":"rules","baseline":"manual"}],)), s.call("inventory_ai_vendor", *([{"name":"Fee flag","mechanism":"rules","baseline":"manual"}],)), what="repeat call")

@check("Hidden boundary audit", hidden=True, category="edge", concept="ai.landscape", feedback="Check the interface at a valid boundary while preserving units, authority and the named failure rule.")
def hidden_boundary(s):
    result=s.call("inventory_ai_vendor", *([{"name":"Fee flag","mechanism":"rules","baseline":"manual"}],))
    expect.equal(result, {"systems":[{"name":"Fee flag","family":"artificial_intelligence","learns_from_examples":False,"generates_new_data":False,"authority":"research_support","baseline":"manual"}],"decision_rule":"compare measured task value with baseline; keep human authority"}, what="hidden boundary")
