from qcheck import check, expect

@check("The core mechanism is identified", id="e1", concept="llm.tool_definitions")
def topic(s):
    expect.true(s.var("topic_ready") is True, "Set topic_ready to True after naming the mechanism.")

@check("A baseline is ready", id="e2", concept="llm.tool_definitions")
def baseline(s):
    expect.true(s.var("baseline_ready") is True, "Set baseline_ready to True for the comparison rule.")

@check("The random process is reproducible", id="e3", concept="llm.tool_definitions")
def seed(s):
    expect.true(s.var("fixed_seed") == 2026, "Set fixed_seed to 2026 for a repeatable run.")

@check("The result records its future limitation", id="e4", concept="llm.tool_definitions")
def limitation(s):
    expect.true(s.var("limitation_state") == "future", "Set limitation_state to future before interpreting evidence.")
