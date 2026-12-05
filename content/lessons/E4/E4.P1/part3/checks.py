from qcheck import check, expect


@check("The decision card is complete", concept="agent.advice_boundary")
def card(s):
    got=s.call("e4_p1_part3",0.79,0.72,seed=2026)
    for key in ("candidate","baseline","difference","beats_baseline","seed","limitations"):
        expect.true(key in got,"The decision card is missing %r." % key)
    expect.close(got["difference"],0.07,kind="numerical",what="difference")
    expect.true(got["beats_baseline"],"A candidate above baseline must beat it.")


@check("A tie is not success", category="edge", concept="agent.advice_boundary")
def tie(s):
    got=s.call("e4_p1_part3",0.72,0.72,seed=2026)
    expect.true(not got["beats_baseline"],"A tie is not a baseline win.")


@check("Invalid inputs are rejected", category="quality", concept="agent.advice_boundary")
def invalid(s):
    expect.raises(ValueError,s.fn("e4_p1_part3"),-0.1,0.7,seed=2026)


@check("Hidden check",hidden=True,category="quality",concept="agent.advice_boundary",
       feedback="The decision part must preserve the seed, measure the baseline difference and state that historical evidence does not prove future performance.")
def hidden(s):
    got=s.call("e4_p1_part3",0.81,0.75,seed=7)
    expect.equal(got["seed"],7,what="seed")
    expect.close(got["difference"],0.06,kind="numerical",what="difference")
    expect.true("future" in got["limitations"].lower(),"The limitations must address future performance.")
