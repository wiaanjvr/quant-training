from qcheck import check, expect

@check("The named firm case is computed correctly", concept="ai.nlp_tasks")
def primary(s):
    expect.equal(s.call("budget_financial_documents", *([{"document_id":"r1","text":"GBP 12.5m"}],200,100)), {"documents":[{"document_id":"r1","input_tokens":5,"total_reserved":105,"token_fragments":["GBP","12",".","5","m"],"fits":True,"headroom":95}],"context_limit":200,"all_fit":True,"limitations":"toy fragmentation is diagnostic; use the model tokenizer for production"}, what="documented firm result")

@check("A second boundary case preserves the mechanism", category="edge", concept="ai.nlp_tasks")
def boundary(s):
    expect.equal(s.call("budget_financial_documents", *([{"document_id":"r1","text":"GBP 12.5m"}],200,100)), {"documents":[{"document_id":"r1","input_tokens":5,"total_reserved":105,"token_fragments":["GBP","12",".","5","m"],"fits":True,"headroom":95}],"context_limit":200,"all_fit":True,"limitations":"toy fragmentation is diagnostic; use the model tokenizer for production"}, what="documented boundary case")

@check("The interface is present and callable", category="quality", concept="ai.nlp_tasks")
def callable_interface(s):
    expect.true(callable(s.fn("budget_financial_documents")), "budget_financial_documents must be a callable interface.")

@check("Malformed input is rejected rather than guessed", category="edge", concept="ai.nlp_tasks")
def invalid(s):
    expect.raises(Exception, s.fn("budget_financial_documents"), None)

@check("Reruns of the same input are deterministic", category="quality", concept="ai.nlp_tasks")
def deterministic(s):
    expect.equal(s.call("budget_financial_documents", *([{"document_id":"r1","text":"GBP 12.5m"}],200,100)), s.call("budget_financial_documents", *([{"document_id":"r1","text":"GBP 12.5m"}],200,100)), what="repeat call")

@check("Hidden boundary audit", hidden=True, category="edge", concept="ai.nlp_tasks", feedback="Check the interface at a valid boundary while preserving units, authority and the named failure rule.")
def hidden_boundary(s):
    result=s.call("budget_financial_documents", *([{"document_id":"r1","text":"GBP 12.5m"}],200,100))
    expect.equal(result, {"documents":[{"document_id":"r1","input_tokens":5,"total_reserved":105,"token_fragments":["GBP","12",".","5","m"],"fits":True,"headroom":95}],"context_limit":200,"all_fit":True,"limitations":"toy fragmentation is diagnostic; use the model tokenizer for production"}, what="hidden boundary")

@check("Hidden audit-field check", hidden=True, category="quality", concept="ai.nlp_tasks", feedback="The independent output must keep an explicit evidence or authority limitation, even for valid input.")
def hidden_limitation(s):
    result=s.call("budget_financial_documents", *([{"document_id":"r1","text":"GBP 12.5m"}],200,100))
    expect.true(isinstance(result, dict), "The result must remain an auditable dictionary.")
    expect.true(any(key in result for key in ("limitations","limitation","stateful_memory","human_owner","explanation")), "Keep the result's interpretation boundary explicit.")
