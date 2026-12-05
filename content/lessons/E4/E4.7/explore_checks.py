from qcheck import check, expect


@check("A primary setting is named", id="e1", concept="agent.guardrails")
def primary(s):
    expect.true(s.var("primary_setting") == "Input, output and action guardrails", "Set primary_setting to the named agent.guardrails concept.")


@check("A secondary setting is named", id="e2", concept="agent.approval_gates")
def secondary(s):
    expect.true(s.var("secondary_setting") == "Human approval gates for consequential actions", "Set secondary_setting to the named agent.approval_gates concept.")


@check("A metric is measured", id="e3", concept="agent.advice_boundary")
def metric(s):
    got=s.var("metric_value")
    expect.true(isinstance(got,(int,float)) and abs(got-0.75)<1e-9, "Set metric_value to 0.75.")


@check("The experiment is reproducible", id="e4", concept="agent.guardrails")
def seed(s):
    expect.true(s.var("seed") == 2026, "Set seed to 2026.")
