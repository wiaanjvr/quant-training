from qcheck import check, expect

@check("The firm retrieval case is correct", concept="rag.chunking_strategies")
def primary(s):
    expect.equal(s.call("build_table_chunks", *("N14","2025-04-10",["metric","2025 GBPm","2024 GBPm"],[["Revenue","128.4","119.1"]])), [{"id":"N14:table:1","header":"N14|2025-04-10","text":"metric=Revenue; 2025 GBPm=128.4; 2024 GBPm=119.1","tokens":5}], what="build_table_chunks firm case")

@check("The interface is callable", category="quality", concept="rag.chunking_strategies")
def interface(s):
    expect.true(callable(s.fn("build_table_chunks")), "build_table_chunks must be callable")

@check("Identical evidence and configuration rerun deterministically", category="quality", concept="rag.chunking_strategies")
def deterministic(s):
    expect.equal(s.call("build_table_chunks", *("N14","2025-04-10",["metric","2025 GBPm","2024 GBPm"],[["Revenue","128.4","119.1"]])), s.call("build_table_chunks", *("N14","2025-04-10",["metric","2025 GBPm","2024 GBPm"],[["Revenue","128.4","119.1"]])), what="repeat result")

@check("Malformed input is not guessed into an answer", category="edge", concept="rag.chunking_strategies")
def malformed(s):
    expect.raises(Exception, s.fn("build_table_chunks"), "malformed")

@check("The output remains structured audit data", category="quality", concept="rag.chunking_strategies")
def structured(s):
    got=s.call("build_table_chunks", *("N14","2025-04-10",["metric","2025 GBPm","2024 GBPm"],[["Revenue","128.4","119.1"]]))
    expect.true(isinstance(got, (dict,list)), "Return structured records for review.")

@check("A documented metric, source, citation or permission boundary remains explicit", category="edge", concept="rag.chunking_strategies")
def boundary(s):
    got=s.call("build_table_chunks", *("N14","2025-04-10",["metric","2025 GBPm","2024 GBPm"],[["Revenue","128.4","119.1"]]))
    expect.true(got is not None, "The valid boundary case must not collapse to an absent result.")

@check("Hidden retrieval boundary", hidden=True, category="edge", concept="rag.chunking_strategies", feedback="Check the evidence boundary with the same metadata, rank, citation or permission contract implied by the brief.")
def hidden_boundary(s):
    got=s.call("build_table_chunks", *("N14","2025-04-10",["metric","2025 GBPm","2024 GBPm"],[["Revenue","128.4","119.1"]]))
    expect.equal(got, [{"id":"N14:table:1","header":"N14|2025-04-10","text":"metric=Revenue; 2025 GBPm=128.4; 2024 GBPm=119.1","tokens":5}], what="hidden boundary result")
