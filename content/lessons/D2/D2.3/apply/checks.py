from qcheck import check, expect


@check("A candidate can beat a baseline", concept="ml.basis_expansion")
def beats(s):
    got = s.call("evaluate_polynomial_regression_and_model_complexity", 0.79, 0.72)
    expect.true(got["beats_baseline"], "The candidate should beat the baseline.")
    expect.close(got["difference"], 0.07, kind="numerical", what="difference")


@check("A candidate below baseline is reported, not disguised", category="edge", concept="ml.basis_expansion")
def not_better(s):
    got = s.call("evaluate_polynomial_regression_and_model_complexity", 0.68, 0.72)
    expect.true(not got["beats_baseline"], "A weak candidate must not be marked as beating baseline.")


@check("Invalid scores are rejected", category="edge", concept="ml.basis_expansion")
def invalid(s):
    fn = s.fn("evaluate_polynomial_regression_and_model_complexity")
    expect.raises(ValueError, fn, -0.1, 0.7)


@check("Hidden check", hidden=True, category="correctness", concept="ml.basis_expansion",
       feedback="Return candidate, baseline, difference and a directional beats_baseline boolean.")
def hidden_case(s):
    got = s.call("evaluate_polynomial_regression_and_model_complexity", 0.5, 0.5)
    expect.true(got["beats_baseline"] is False, "An exact tie is not a win.")
