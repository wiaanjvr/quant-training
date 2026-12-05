from qcheck import check, expect


@check("The result has a mean and spread", concept="ml.glm")
def result_shape(s):
    got = s.call("analyze_generalised_linear_models", [1.0, 2.0, 3.0, 4.0])
    expect.is_type(got, dict, what="analyze_generalised_linear_models(...)")
    expect.close(got["mean"], 2.5, kind="closed_form", what="mean")
    expect.close(got["spread"], 3.0, kind="closed_form", what="spread")


@check("Empty observations are rejected", category="edge", concept="ml.glm")
def empty(s):
    expect.raises(ValueError, s.fn("analyze_generalised_linear_models",), [])


@check("The calculation works on negative and mixed values", category="numerical", concept="ml.glm")
def mixed(s):
    got = s.call("analyze_generalised_linear_models", [-4.0, -1.0, 3.0])
    expect.close(got["mean"], -2 / 3, kind="closed_form", what="mean")
    expect.close(got["spread"], 7.0, kind="closed_form", what="spread")


@check("Hidden check", hidden=True, category="correctness", concept="ml.glm",
       feedback="Validate the list, calculate the arithmetic mean and report the maximum minus the minimum.")
def hidden_case(s):
    got = s.call("analyze_generalised_linear_models", [10.0, 10.0, 10.0])
    expect.close(got["mean"], 10.0, kind="closed_form", what="mean")
    expect.close(got["spread"], 0.0, kind="closed_form", what="spread")
