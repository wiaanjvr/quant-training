from qcheck import check, expect


@check("A primary setting is named", id="e1", concept="agent.orchestrator_workers")
def primary(s):
    expect.true(s.var("primary_setting") == "Orchestrator-worker and handoff patterns", "Set primary_setting to the named agent.orchestrator_workers concept.")


@check("A secondary setting is named", id="e2", concept="agent.message_contracts")
def secondary(s):
    expect.true(s.var("secondary_setting") == "Typed message contracts between agents", "Set secondary_setting to the named agent.message_contracts concept.")


@check("A metric is measured", id="e3", concept="agent.multi_agent_costs")
def metric(s):
    got=s.var("metric_value")
    expect.true(isinstance(got,(int,float)) and abs(got-0.75)<1e-9, "Set metric_value to 0.75.")


@check("The experiment is reproducible", id="e4", concept="agent.orchestrator_workers")
def seed(s):
    expect.true(s.var("seed") == 2026, "Set seed to 2026.")
