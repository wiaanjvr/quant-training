from qcheck import check, expect


@check("A candidate can beat a baseline", concept="rl.mdp")
def beats(s):
    got = s.call("evaluate_agents_environments_and_the_decision_loop", 0.79, 0.72)
    expect.true(got["beats_baseline"], "The candidate should beat the baseline.")
    expect.close(got["difference"], 0.07, kind="numerical", what="difference")


@check("A candidate below baseline is reported, not disguised", category="edge", concept="rl.mdp")
def not_better(s):
    got = s.call("evaluate_agents_environments_and_the_decision_loop", 0.68, 0.72)
    expect.true(not got["beats_baseline"], "A weak candidate must not be marked as beating baseline.")


@check("Invalid scores are rejected", category="edge", concept="rl.mdp")
def invalid(s):
    fn = s.fn("evaluate_agents_environments_and_the_decision_loop")
    expect.raises(ValueError, fn, -0.1, 0.7)


@check("Hidden check", hidden=True, category="correctness", concept="rl.mdp",
       feedback="Return candidate, baseline, difference and a directional beats_baseline boolean.")
def hidden_case(s):
    got = s.call("evaluate_agents_environments_and_the_decision_loop", 0.5, 0.5)
    expect.true(got["beats_baseline"] is False, "An exact tie is not a win.")
