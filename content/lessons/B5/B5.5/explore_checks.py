from qcheck import check, expect


def _number(s, name):
    return float(s.var(name))


@check("ess_small computed")
def e1(s):
    value = _number(s, "ess_small")
    expect.true(5 < value < 200, f"ess_small is {value:.0f}; with steps of 0.002 a 20,000-step chain should have an effective sample size of a few dozen.")


@check("sd_dropped computed")
def e2(s):
    value = _number(s, "sd_dropped")
    expect.true(0.0199 < value < 0.0212, f"sd_dropped is {value:.5f}; it should be the standard deviation of the accepted states only.")


@check("rhat_sticky computed")
def e3(s):
    value = _number(s, "rhat_sticky")
    expect.true(value > 1.05, f"rhat_sticky is {value:.3f}; four slow chains from far-apart starts should give an R-hat well above 1.01.")


@check("mean_no_jacobian computed")
def e4(s):
    value = _number(s, "mean_no_jacobian")
    expect.true(1.85 < value < 2.15, f"mean_no_jacobian is {value:.3f}; without the Jacobian the chain samples a Gamma(2, 1), mean 2.")
