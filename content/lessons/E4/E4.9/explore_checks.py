from qcheck import check, expect


@check("A primary setting is named", id="e1", concept="agent.trajectory_eval")
def primary(s):
    expect.true(s.var("primary_setting") == "Evaluating trajectories, not just answers", "Set primary_setting to the named agent.trajectory_eval concept.")


@check("A secondary setting is named", id="e2", concept="agent.task_suites")
def secondary(s):
    expect.true(s.var("secondary_setting") == "Task suites with deterministic fixtures", "Set secondary_setting to the named agent.task_suites concept.")


@check("A metric is measured", id="e3", concept="agent.regression_gates")
def metric(s):
    got=s.var("metric_value")
    expect.true(isinstance(got,(int,float)) and abs(got-0.75)<1e-9, "Set metric_value to 0.75.")


@check("The experiment is reproducible", id="e4", concept="agent.trajectory_eval")
def seed(s):
    expect.true(s.var("seed") == 2026, "Set seed to 2026.")
