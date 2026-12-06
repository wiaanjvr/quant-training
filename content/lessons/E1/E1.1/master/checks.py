from qcheck import check, expect

@check("The named firm case is computed correctly", concept="ai.landscape")
def primary(s):
    expect.equal(s.call("approve_ai_inventory", *([{"name":"Fee flag","mechanism":"rules","baseline":"manual"},{"name":"Drafter","mechanism":"generative","baseline":"manual"}], "manual")), {"eligible":["Fee flag","Drafter"],"eligible_count":2,"human_owner":"authorised analyst","limitations":"mechanism labels do not establish quality, safety or future performance"}, what="documented firm result")

@check("A second boundary case preserves the mechanism", category="edge", concept="ai.landscape")
def boundary(s):
    expect.equal(s.call("approve_ai_inventory", *([{"name":"Fee flag","mechanism":"rules","baseline":"manual"},{"name":"Drafter","mechanism":"generative","baseline":"manual"}], "manual")), {"eligible":["Fee flag","Drafter"],"eligible_count":2,"human_owner":"authorised analyst","limitations":"mechanism labels do not establish quality, safety or future performance"}, what="documented boundary case")

@check("The interface is present and callable", category="quality", concept="ai.landscape")
def callable_interface(s):
    expect.true(callable(s.fn("approve_ai_inventory")), "approve_ai_inventory must be a callable interface.")

@check("Malformed input is rejected rather than guessed", category="edge", concept="ai.landscape")
def invalid(s):
    expect.raises(Exception, s.fn("approve_ai_inventory"), None)

@check("Reruns of the same input are deterministic", category="quality", concept="ai.landscape")
def deterministic(s):
    expect.equal(s.call("approve_ai_inventory", *([{"name":"Fee flag","mechanism":"rules","baseline":"manual"},{"name":"Drafter","mechanism":"generative","baseline":"manual"}], "manual")), s.call("approve_ai_inventory", *([{"name":"Fee flag","mechanism":"rules","baseline":"manual"},{"name":"Drafter","mechanism":"generative","baseline":"manual"}], "manual")), what="repeat call")

@check("Hidden boundary audit", hidden=True, category="edge", concept="ai.landscape", feedback="Check the interface at a valid boundary while preserving units, authority and the named failure rule.")
def hidden_boundary(s):
    result=s.call("approve_ai_inventory", *([{"name":"Fee flag","mechanism":"rules","baseline":"manual"},{"name":"Drafter","mechanism":"generative","baseline":"manual"}], "manual"))
    expect.equal(result, {"eligible":["Fee flag","Drafter"],"eligible_count":2,"human_owner":"authorised analyst","limitations":"mechanism labels do not establish quality, safety or future performance"}, what="hidden boundary")

@check("Hidden audit-field check", hidden=True, category="quality", concept="ai.landscape", feedback="The independent output must keep an explicit evidence or authority limitation, even for valid input.")
def hidden_limitation(s):
    result=s.call("approve_ai_inventory", *([{"name":"Fee flag","mechanism":"rules","baseline":"manual"},{"name":"Drafter","mechanism":"generative","baseline":"manual"}], "manual"))
    expect.true(isinstance(result, dict), "The result must remain an auditable dictionary.")
    expect.true(any(key in result for key in ("limitations","limitation","stateful_memory","human_owner","explanation")), "Keep the result's interpretation boundary explicit.")
