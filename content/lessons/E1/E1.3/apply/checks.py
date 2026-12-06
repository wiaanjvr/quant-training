from qcheck import check, expect

@check("The named firm case is computed correctly", concept="ai.nlp_tasks")
def primary(s):
    expect.equal(s.call("inspect_report_text", *([{"document_id":"r1","text":"GBP 12.5m"}],100)), {"documents":[{"document_id":"r1","input_tokens":5,"total_reserved":105,"token_fragments":["GBP","12",".","5","m"]}],"output_reserve":100,"unit":"tokens"}, what="documented firm result")

@check("A second boundary case preserves the mechanism", category="edge", concept="ai.nlp_tasks")
def boundary(s):
    expect.equal(s.call("inspect_report_text", *([{"document_id":"r1","text":"GBP 12.5m"}],100)), {"documents":[{"document_id":"r1","input_tokens":5,"total_reserved":105,"token_fragments":["GBP","12",".","5","m"]}],"output_reserve":100,"unit":"tokens"}, what="documented boundary case")

@check("The interface is present and callable", category="quality", concept="ai.nlp_tasks")
def callable_interface(s):
    expect.true(callable(s.fn("inspect_report_text")), "inspect_report_text must be a callable interface.")

@check("Malformed input is rejected rather than guessed", category="edge", concept="ai.nlp_tasks")
def invalid(s):
    expect.raises(Exception, s.fn("inspect_report_text"), None)

@check("Reruns of the same input are deterministic", category="quality", concept="ai.nlp_tasks")
def deterministic(s):
    expect.equal(s.call("inspect_report_text", *([{"document_id":"r1","text":"GBP 12.5m"}],100)), s.call("inspect_report_text", *([{"document_id":"r1","text":"GBP 12.5m"}],100)), what="repeat call")

@check("Hidden boundary audit", hidden=True, category="edge", concept="ai.nlp_tasks", feedback="Check the interface at a valid boundary while preserving units, authority and the named failure rule.")
def hidden_boundary(s):
    result=s.call("inspect_report_text", *([{"document_id":"r1","text":"GBP 12.5m"}],100))
    expect.equal(result, {"documents":[{"document_id":"r1","input_tokens":5,"total_reserved":105,"token_fragments":["GBP","12",".","5","m"]}],"output_reserve":100,"unit":"tokens"}, what="hidden boundary")
