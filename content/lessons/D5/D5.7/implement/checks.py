from qcheck import check, expect


@check("The result has a mean and spread", concept="ts.lag_features")
def result_shape(s):
    got = s.call("analyze_feature_based_forecasting", [1.0, 2.0, 3.0, 4.0])
    expect.is_type(got, dict, what="analyze_feature_based_forecasting(...)")
    expect.close(got["mean"], 2.5, kind="closed_form", what="mean")
    expect.close(got["spread"], 3.0, kind="closed_form", what="spread")


@check("Empty observations are rejected", category="edge", concept="ts.lag_features")
def empty(s):
    expect.raises(ValueError, s.fn("analyze_feature_based_forecasting",), [])


@check("The calculation works on negative and mixed values", category="numerical", concept="ts.lag_features")
def mixed(s):
    got = s.call("analyze_feature_based_forecasting", [-4.0, -1.0, 3.0])
    expect.close(got["mean"], -2 / 3, kind="closed_form", what="mean")
    expect.close(got["spread"], 7.0, kind="closed_form", what="spread")


@check("Hidden check", hidden=True, category="correctness", concept="ts.lag_features",
       feedback="Validate the list, calculate the arithmetic mean and report the maximum minus the minimum.")
def hidden_case(s):
    got = s.call("analyze_feature_based_forecasting", [10.0, 10.0, 10.0])
    expect.close(got["mean"], 10.0, kind="closed_form", what="mean")
    expect.close(got["spread"], 0.0, kind="closed_form", what="spread")
