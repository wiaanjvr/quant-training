from qcheck import check, expect


@check("A primary setting is named", id="e1", concept="agent.planning")
def primary(s):
    expect.true(s.var("primary_setting") == "Plan-then-execute and task decomposition", "Set primary_setting to the named agent.planning concept.")


@check("A secondary setting is named", id="e2", concept="agent.reflection")
def secondary(s):
    expect.true(s.var("secondary_setting") == "Self-critique and verification steps", "Set secondary_setting to the named agent.reflection concept.")


@check("A metric is measured", id="e3", concept="agent.loop_budget")
def metric(s):
    got=s.var("metric_value")
    expect.true(isinstance(got,(int,float)) and abs(got-0.75)<1e-9, "Set metric_value to 0.75.")


@check("The experiment is reproducible", id="e4", concept="agent.planning")
def seed(s):
    expect.true(s.var("seed") == 2026, "Set seed to 2026.")
