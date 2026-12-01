from qcheck import check, expect


def _number(s, name):
    value = s.var(name)
    expect.true(isinstance(value, (int, float)) and not isinstance(value, bool), f"`{name}` should be a number")
    return float(value)


@check("book equity in place of market equity")
def e1(s):
    expect.true(abs(_number(s, "equity_value") - 688.54) < 1e-6, "set `equity_value` to BKL's book equity, 688.54")
    expect.true(_number(s, "wacc") < 0.14, "run the code so that `wacc` is recomputed")


@check("no tax shield")
def e2(s):
    expect.true(_number(s, "tax_rate") == 0.0, "set `tax_rate` to 0")
    expect.true(s.error is None, "run the code without errors")


@check("the circular valuation converges")
def e3(s):
    expect.true(int(_number(s, "iterations")) >= 10, "set `iterations` to 10 or more")
    rate = _number(s, "rate")
    value = _number(s, "enterprise_value")
    weight = _number(s, "guess_equity_weight")
    debt = _number(s, "private_debt")
    implied_rate = weight * _number(s, "cost_of_equity") + (1 - weight) * _number(s, "cost_of_debt") * (1 - _number(s, "tax_rate"))
    expect.true(abs(implied_rate - rate) < 1e-6, "run enough steps for the WACC to stop changing")
    expect.true(abs((value - debt) / value - weight) < 1e-9, "keep the loop as it is: value, then weights")
    expect.true(rate > _number(s, "growth"), "the WACC should be above the growth rate")
