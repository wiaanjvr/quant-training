from qcheck import check, expect


@check("A primary setting is named", id="e1", concept="agent.strands")
def primary(s):
    expect.true(s.var("primary_setting") == "AWS Strands Agents: model-driven loops and built-in AWS tooling", "Set primary_setting to the named agent.strands concept.")


@check("A secondary setting is named", id="e2", concept="agent.framework_tradeoffs")
def secondary(s):
    expect.true(s.var("secondary_setting") == "PydanticAI versus Strands versus no framework: when to use each", "Set secondary_setting to the named agent.framework_tradeoffs concept.")


@check("A metric is measured", id="e3", concept="agent.portability")
def metric(s):
    got=s.var("metric_value")
    expect.true(isinstance(got,(int,float)) and abs(got-0.75)<1e-9, "Set metric_value to 0.75.")


@check("The experiment is reproducible", id="e4", concept="agent.strands")
def seed(s):
    expect.true(s.var("seed") == 2026, "Set seed to 2026.")
