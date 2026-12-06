from qcheck import check, expect

@check("The firm retrieval case is correct", concept="rag.retrieval_metrics")
def primary(s):
    expect.equal(s.call("evaluate_golden_set", *([{"question":"BRW margin","results":["B","X","A"],"relevance":{"A":3,"B":2,"C":1},"expected_facts":["FY2025 margin"],"slice":"single_hop"}],2,0.3)), {"rows":[{"question":"BRW margin","slice":"single_hop","recall_at_k":0.3333333333333333,"mrr":1.0,"ndcg":0.46927872602275644,"k":2,"expected_fact_count":1}],"means":{"recall_at_k":0.3333333333333333,"mrr":1.0,"ndcg":0.46927872602275644},"sample_size":1,"k":2,"passes":True,"limitations":"golden-set evidence is sample, corpus and version specific; it does not establish future quality"}, what="evaluate_golden_set firm case")

@check("The interface is callable", category="quality", concept="rag.retrieval_metrics")
def interface(s):
    expect.true(callable(s.fn("evaluate_golden_set")), "evaluate_golden_set must be callable")

@check("Identical evidence and configuration rerun deterministically", category="quality", concept="rag.retrieval_metrics")
def deterministic(s):
    expect.equal(s.call("evaluate_golden_set", *([{"question":"BRW margin","results":["B","X","A"],"relevance":{"A":3,"B":2,"C":1},"expected_facts":["FY2025 margin"],"slice":"single_hop"}],2,0.3)), s.call("evaluate_golden_set", *([{"question":"BRW margin","results":["B","X","A"],"relevance":{"A":3,"B":2,"C":1},"expected_facts":["FY2025 margin"],"slice":"single_hop"}],2,0.3)), what="repeat result")

@check("Malformed input is not guessed into an answer", category="edge", concept="rag.retrieval_metrics")
def malformed(s):
    expect.raises(Exception, s.fn("evaluate_golden_set"), "malformed")

@check("The output remains structured audit data", category="quality", concept="rag.retrieval_metrics")
def structured(s):
    got=s.call("evaluate_golden_set", *([{"question":"BRW margin","results":["B","X","A"],"relevance":{"A":3,"B":2,"C":1},"expected_facts":["FY2025 margin"],"slice":"single_hop"}],2,0.3))
    expect.true(isinstance(got, (dict,list)), "Return structured records for review.")

@check("A documented metric, source, citation or permission boundary remains explicit", category="edge", concept="rag.retrieval_metrics")
def boundary(s):
    got=s.call("evaluate_golden_set", *([{"question":"BRW margin","results":["B","X","A"],"relevance":{"A":3,"B":2,"C":1},"expected_facts":["FY2025 margin"],"slice":"single_hop"}],2,0.3))
    expect.true(got is not None, "The valid boundary case must not collapse to an absent result.")

@check("Hidden retrieval boundary", hidden=True, category="edge", concept="rag.retrieval_metrics", feedback="Check the evidence boundary with the same metadata, rank, citation or permission contract implied by the brief.")
def hidden_boundary(s):
    got=s.call("evaluate_golden_set", *([{"question":"BRW margin","results":["B","X","A"],"relevance":{"A":3,"B":2,"C":1},"expected_facts":["FY2025 margin"],"slice":"single_hop"}],2,0.3))
    expect.equal(got, {"rows":[{"question":"BRW margin","slice":"single_hop","recall_at_k":0.3333333333333333,"mrr":1.0,"ndcg":0.46927872602275644,"k":2,"expected_fact_count":1}],"means":{"recall_at_k":0.3333333333333333,"mrr":1.0,"ndcg":0.46927872602275644},"sample_size":1,"k":2,"passes":True,"limitations":"golden-set evidence is sample, corpus and version specific; it does not establish future quality"}, what="hidden boundary result")

@check("Hidden failure-handling audit", hidden=True, category="quality", concept="rag.retrieval_metrics", feedback="An open RAG design must preserve an explicit limitation or abstention state.")
def hidden_failure_state(s):
    got=s.call("evaluate_golden_set", *([{"question":"BRW margin","results":["B","X","A"],"relevance":{"A":3,"B":2,"C":1},"expected_facts":["FY2025 margin"],"slice":"single_hop"}],2,0.3))
    expect.true(isinstance(got,dict) and ("limitations" in got or "answer_state" in got), "Preserve the evidence boundary in the returned state.")
