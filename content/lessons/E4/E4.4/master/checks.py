from qcheck import check, expect

STATE={"checkpoint":{"version":2,"next_step":"verify","completed":["retrieve"],"status":"ready"},
       "updates":[{"version":2,"operation_id":"op-ratio","result":"ratio"}],
       "memory":[{"key":"ignore-2020","scope":"research","valid_until":40,"value":True},
                {"key":"client-old","scope":"family-a","valid_until":40,"value":"secret"}],
       "scope":"research","as_of":10}

@check("A ready checkpoint resumes once", concept="agent.state_machines")
def resume(s):
    got=s.call("analyze_e4_4_master",STATE)
    expect.equal(got["completed"],["retrieve","ratio"],what="completed")
    expect.equal(got["final_version"],3,what="final_version")

@check("An operation replay is applied once", category="edge", concept="agent.short_term_memory")
def replay(s):
    state=dict(STATE,updates=[STATE["updates"][0],STATE["updates"][0]])
    got=s.call("analyze_e4_4_master",state)
    expect.equal(got["completed"],["retrieve","ratio"],what="completed")

@check("Version mismatch is a conflict", category="edge", concept="agent.state_machines")
def conflict(s):
    state=dict(STATE,updates=[dict(STATE["updates"][0],version=1)])
    got=s.call("analyze_e4_4_master",state)
    expect.equal(got["conflicts"],["op-ratio"],what="conflicts")
    expect.true(not got["resumable"],"Conflicted state cannot resume blindly.")

@check("Memory is filtered by scope and date", category="edge", concept="agent.long_term_memory")
def scope(s):
    state=dict(STATE,memory=STATE["memory"]+[{"key":"expired","scope":"research","valid_until":9,"value":True}])
    expect.equal(s.call("analyze_e4_4_master",state)["recalled"],[{"key":"ignore-2020","value":True}],what="recalled")

@check("A finished checkpoint does not replay work", concept="agent.state_machines")
def done(s):
    state=dict(STATE,checkpoint=dict(STATE["checkpoint"],status="done"))
    got=s.call("analyze_e4_4_master",state)
    expect.equal(got["completed"],["retrieve"],what="completed")
    expect.true(not got["resumable"],"Done state is terminal.")

@check("Input state is preserved", category="quality", concept="agent.short_term_memory")
def immutable(s):
    state={"checkpoint":{"version":0,"next_step":"load","completed":[],"status":"ready"},"updates":[],"memory":[],"scope":"x","as_of":1}
    s.expect_no_mutation("analyze_e4_4_master",state)

@check("Hidden", hidden=True, category="edge", concept="agent.long_term_memory",
       feedback="The same operation id with changed results is a state conflict even when the version field matches.")
def hidden_changed(s):
    first=STATE["updates"][0]; changed=dict(first,result="wrong-ratio")
    got=s.call("analyze_e4_4_master",dict(STATE,updates=[first,changed]))
    expect.equal(got["conflicts"],["op-ratio"],what="conflicts")

@check("Hidden", hidden=True, category="quality", concept="agent.state_machines",
       feedback="Checkpoint status, version and memory dates form one typed resumability contract.")
def hidden_types(s):
    state=dict(STATE,checkpoint=dict(STATE["checkpoint"],version=True))
    expect.raises(ValueError,s.fn("analyze_e4_4_master"),state)
