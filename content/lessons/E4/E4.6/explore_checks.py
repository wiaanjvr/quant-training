from qcheck import check, expect


@check("A primary setting is named", id="e1", concept="agent.failure_taxonomy")
def primary(s):
    expect.true(s.var("primary_setting") == "How agents fail: loops, tool errors, drift and silent wrong answers", "Set primary_setting to the named agent.failure_taxonomy concept.")


@check("A secondary setting is named", id="e2", concept="agent.retries_timeouts")
def secondary(s):
    expect.true(s.var("secondary_setting") == "Retries, timeouts and idempotent tools", "Set secondary_setting to the named agent.retries_timeouts concept.")


@check("A metric is measured", id="e3", concept="agent.graceful_degradation")
def metric(s):
    got=s.var("metric_value")
    expect.true(isinstance(got,(int,float)) and abs(got-0.75)<1e-9, "Set metric_value to 0.75.")


@check("The experiment is reproducible", id="e4", concept="agent.failure_taxonomy")
def seed(s):
    expect.true(s.var("seed") == 2026, "Set seed to 2026.")
