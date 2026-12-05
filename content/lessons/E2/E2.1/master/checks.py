from qcheck import check, expect

@check("The model card is complete", concept="llm.prompt_structure")
def card(s):
    got=s.call("master_e2_1",0.79,0.72,seed=2026)
    for key in ("candidate","baseline","difference","beats_baseline","seed","limitations"):
        expect.true(key in got,"The model card is missing %r." % key)
    expect.close(got["difference"],0.07,kind="numerical",what="difference")

@check("A tie is not evidence of success", category="edge", concept="llm.prompt_structure")
def tie(s):
    got=s.call("master_e2_1",0.72,0.72,seed=2026)
    expect.true(not got["beats_baseline"], "A tie is not a baseline win.")

@check("Invalid values are rejected", category="edge", concept="llm.prompt_structure")
def invalid(s):
    expect.raises(ValueError,s.fn("master_e2_1"),-0.1,0.7,seed=2026)

@check("The limitation rules out future profit", category="quality", concept="llm.prompt_iteration")
def limitation(s):
    got=s.call("master_e2_1",0.81,0.75,seed=7)
    expect.true("future" in got["limitations"].lower(), "The limitation should address future performance.")

@check("Hidden correctness check", hidden=True, category="correctness", concept="llm.prompt_structure", feedback="Report the seed, candidate, baseline, difference and an honest limitation.")
def hidden_one(s):
    got=s.call("master_e2_1",0.81,0.75,seed=7)
    expect.equal(got["seed"],7,what="seed")
    expect.close(got["difference"],0.06,kind="numerical",what="difference")

@check("Hidden edge check", hidden=True, category="edge", concept="llm.prompt_structure", feedback="Reject invalid seeds and scores and do not present a tie as a win.")
def hidden_two(s):
    expect.raises(ValueError,s.fn("master_e2_1"),0.5,0.5,seed=-1)
