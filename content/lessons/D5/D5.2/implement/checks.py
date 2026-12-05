from qcheck import check, expect


@check("The result has a mean and spread", concept="ts.acf_pacf")
def result_shape(s):
    got = s.call("analyze_autocorrelation", [1.0, 2.0, 3.0, 4.0])
    expect.is_type(got, dict, what="analyze_autocorrelation(...)")
    expect.close(got["mean"], 2.5, kind="closed_form", what="mean")
    expect.close(got["spread"], 3.0, kind="closed_form", what="spread")


@check("Empty observations are rejected", category="edge", concept="ts.acf_pacf")
def empty(s):
    expect.raises(ValueError, s.fn("analyze_autocorrelation",), [])


@check("The calculation works on negative and mixed values", category="numerical", concept="ts.acf_pacf")
def mixed(s):
    got = s.call("analyze_autocorrelation", [-4.0, -1.0, 3.0])
    expect.close(got["mean"], -2 / 3, kind="closed_form", what="mean")
    expect.close(got["spread"], 7.0, kind="closed_form", what="spread")


@check("Hidden check", hidden=True, category="correctness", concept="ts.acf_pacf",
       feedback="Validate the list, calculate the arithmetic mean and report the maximum minus the minimum.")
def hidden_case(s):
    got = s.call("analyze_autocorrelation", [10.0, 10.0, 10.0])
    expect.close(got["mean"], 10.0, kind="closed_form", what="mean")
    expect.close(got["spread"], 0.0, kind="closed_form", what="spread")
