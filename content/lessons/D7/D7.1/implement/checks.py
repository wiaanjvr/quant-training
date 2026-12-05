from qcheck import check, expect


@check("The result has a mean and spread", concept="dl.perceptron")
def result_shape(s):
    got = s.call("analyze_perceptrons_and_neural_network_fundamentals", [1.0, 2.0, 3.0, 4.0])
    expect.is_type(got, dict, what="analyze_perceptrons_and_neural_network_fundamentals(...)")
    expect.close(got["mean"], 2.5, kind="closed_form", what="mean")
    expect.close(got["spread"], 3.0, kind="closed_form", what="spread")


@check("Empty observations are rejected", category="edge", concept="dl.perceptron")
def empty(s):
    expect.raises(ValueError, s.fn("analyze_perceptrons_and_neural_network_fundamentals",), [])


@check("The calculation works on negative and mixed values", category="numerical", concept="dl.perceptron")
def mixed(s):
    got = s.call("analyze_perceptrons_and_neural_network_fundamentals", [-4.0, -1.0, 3.0])
    expect.close(got["mean"], -2 / 3, kind="closed_form", what="mean")
    expect.close(got["spread"], 7.0, kind="closed_form", what="spread")


@check("Hidden check", hidden=True, category="correctness", concept="dl.perceptron",
       feedback="Validate the list, calculate the arithmetic mean and report the maximum minus the minimum.")
def hidden_case(s):
    got = s.call("analyze_perceptrons_and_neural_network_fundamentals", [10.0, 10.0, 10.0])
    expect.close(got["mean"], 10.0, kind="closed_form", what="mean")
    expect.close(got["spread"], 0.0, kind="closed_form", what="spread")
