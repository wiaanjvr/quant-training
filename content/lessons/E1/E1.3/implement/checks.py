from qcheck import check, expect

@check("The named firm case is computed correctly", concept="ai.nlp_tasks")
def primary(s):
    expect.equal(s.call("tokenise_financial_text", *("GBP 1,204.50",)), {"tokens":["GBP","1",",","204",".","50"],"count":6,"estimated_input_cost_usd":0.000024,"warning":"toy tokenizer; production must use the target model tokenizer"}, what="documented firm result")

@check("A second boundary case preserves the mechanism", category="edge", concept="ai.nlp_tasks")
def boundary(s):
    expect.equal(s.call("tokenise_financial_text", *("ROE-17.4%",)), {"tokens":["ROE","-","17",".","4","%"],"count":6,"estimated_input_cost_usd":0.000024,"warning":"toy tokenizer; production must use the target model tokenizer"}, what="documented boundary case")

@check("The interface is present and callable", category="quality", concept="ai.nlp_tasks")
def callable_interface(s):
    expect.true(callable(s.fn("tokenise_financial_text")), "tokenise_financial_text must be a callable interface.")

@check("Malformed input is rejected rather than guessed", category="edge", concept="ai.nlp_tasks")
def invalid(s):
    expect.raises(Exception, s.fn("tokenise_financial_text"), None)

@check("Reruns of the same input are deterministic", category="quality", concept="ai.nlp_tasks")
def deterministic(s):
    expect.equal(s.call("tokenise_financial_text", *("GBP 1,204.50",)), s.call("tokenise_financial_text", *("GBP 1,204.50",)), what="repeat call")

@check("Hidden boundary audit", hidden=True, category="edge", concept="ai.nlp_tasks", feedback="Check the interface at a valid boundary while preserving units, authority and the named failure rule.")
def hidden_boundary(s):
    result=s.call("tokenise_financial_text", *("ROE-17.4%",))
    expect.equal(result, {"tokens":["ROE","-","17",".","4","%"],"count":6,"estimated_input_cost_usd":0.000024,"warning":"toy tokenizer; production must use the target model tokenizer"}, what="hidden boundary")
