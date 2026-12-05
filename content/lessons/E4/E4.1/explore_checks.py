from qcheck import check, expect


@check("A primary setting is named", id="e1", concept="agent.loop")
def primary(s):
    expect.true(s.var("primary_setting") == "The agent loop: model, tools and stop conditions", "Set primary_setting to the named agent.loop concept.")


@check("A secondary setting is named", id="e2", concept="agent.workflow_vs_agent")
def secondary(s):
    expect.true(s.var("secondary_setting") == "Workflows versus agents: use the least autonomy that works", "Set secondary_setting to the named agent.workflow_vs_agent concept.")


@check("A metric is measured", id="e3", concept="agent.workflow_vs_agent")
def metric(s):
    got=s.var("metric_value")
    expect.true(isinstance(got,(int,float)) and abs(got-0.75)<1e-9, "Set metric_value to 0.75.")


@check("The experiment is reproducible", id="e4", concept="agent.loop")
def seed(s):
    expect.true(s.var("seed") == 2026, "Set seed to 2026.")
