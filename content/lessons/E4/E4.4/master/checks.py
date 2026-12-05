from qcheck import check, expect


@check("The evidence card is complete", concept="agent.short_term_memory")
def card(s):
    got=s.call("model_card_e4_4",0.79,0.72,seed=2026)
    for key in ("candidate","baseline","difference","beats_baseline","seed","limitations"):
        expect.true(key in got,"The evidence card is missing %r." % key)
    expect.close(got["difference"],0.07,kind="numerical",what="difference")
    expect.true(got["beats_baseline"],"A candidate above baseline must beat it.")


@check("An exact tie is not success", category="edge", concept="agent.short_term_memory")
def tie(s):
    got=s.call("model_card_e4_4",0.72,0.72,seed=2026)
    expect.true(not got["beats_baseline"],"A tie is not a baseline win.")


@check("Invalid scores and seeds are rejected", category="quality", concept="agent.state_machines")
def invalid(s):
    expect.raises(ValueError,s.fn("model_card_e4_4"),-0.1,0.7,seed=2026)


@check("Hidden check",hidden=True,category="correctness",concept="agent.short_term_memory",
       feedback="The evidence card must report the seed and baseline difference and state that historical evidence does not prove future performance.")
def hidden(s):
    got=s.call("model_card_e4_4",0.81,0.75,seed=7)
    expect.equal(got["seed"],7,what="seed")
    expect.close(got["difference"],0.06,kind="numerical",what="difference")
    expect.true("future" in got["limitations"].lower(),"The limitations must address future performance.")
