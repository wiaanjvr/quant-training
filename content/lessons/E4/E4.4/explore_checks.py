from qcheck import check, expect


@check("A primary setting is named", id="e1", concept="agent.short_term_memory")
def primary(s):
    expect.true(s.var("primary_setting") == "Conversation state and context compaction", "Set primary_setting to the named agent.short_term_memory concept.")


@check("A secondary setting is named", id="e2", concept="agent.long_term_memory")
def secondary(s):
    expect.true(s.var("secondary_setting") == "Long-term memory: what to store and what to retrieve", "Set secondary_setting to the named agent.long_term_memory concept.")


@check("A metric is measured", id="e3", concept="agent.state_machines")
def metric(s):
    got=s.var("metric_value")
    expect.true(isinstance(got,(int,float)) and abs(got-0.75)<1e-9, "Set metric_value to 0.75.")


@check("The experiment is reproducible", id="e4", concept="agent.short_term_memory")
def seed(s):
    expect.true(s.var("seed") == 2026, "Set seed to 2026.")
