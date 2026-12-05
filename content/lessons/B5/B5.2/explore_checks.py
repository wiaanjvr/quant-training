from qcheck import check, expect


def _number(s, name):
    return float(s.var(name))


@check("rho_anti computed")
def e1(s):
    value = _number(s, "rho_anti")
    expect.true(-0.62 < value < -0.54, f"rho_anti is {value:.3f}; it should be the correlation of payoff(z) with payoff(-z).")


@check("wrong_sign_ratio computed")
def e2(s):
    value = _number(s, "wrong_sign_ratio")
    expect.true(0.24 < value < 0.32, f"wrong_sign_ratio is {value:.3f}; it should be Var(plain) / Var(plain + gamma (G - E[G])).")


@check("overshoot_ratio computed")
def e3(s):
    value = _number(s, "overshoot_ratio")
    expect.true(1.0 < value < 8.0, f"overshoot_ratio is {value:.3f}; it should be p(1 - p) over the variance of the weighted values with the shift doubled.")


@check("tail_share computed")
def e4(s):
    value = _number(s, "tail_share")
    expect.true(0.45 < value < 0.55, f"tail_share is {value:.3f}; it should be the share of the shifted draws that hit the loss.")
