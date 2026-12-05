from qcheck import check, expect


@check("A primary setting is named", id="e1", concept="agent.tool_design")
def primary(s):
    expect.true(s.var("primary_setting") == "Designing tools an agent can use correctly", "Set primary_setting to the named agent.tool_design concept.")


@check("A secondary setting is named", id="e2", concept="agent.pydantic_ai")
def secondary(s):
    expect.true(s.var("secondary_setting") == "PydanticAI: typed agents, dependencies and structured results", "Set secondary_setting to the named agent.pydantic_ai concept.")


@check("A metric is measured", id="e3", concept="agent.testing_agents")
def metric(s):
    got=s.var("metric_value")
    expect.true(isinstance(got,(int,float)) and abs(got-0.75)<1e-9, "Set metric_value to 0.75.")


@check("The experiment is reproducible", id="e4", concept="agent.tool_design")
def seed(s):
    expect.true(s.var("seed") == 2026, "Set seed to 2026.")
