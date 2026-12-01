from qcheck import check, expect


def _number(s, name):
    value = s.var(name)
    expect.true(isinstance(value, (int, float)) and not isinstance(value, bool), f"`{name}` should be a number")
    return float(value)


@check("brentq given a bracket with no sign change")
def e1(s):
    expect.true(s.error is not None and s.error["type"] == "ValueError", "change `high` so that brentq raises ValueError")


@check("a bond priced at par")
def e2(s):
    expect.true(s.error is None, "run the code without errors")
    expect.true(abs(_number(s, "price") - 100.0) < 1e-9, "set `price` to 100")
    expect.true(abs(_number(s, "ytm") - _number(s, "coupon_rate")) < 1e-8, "`ytm` should now equal the coupon rate")


@check("the cost of equity in dollars")
def e3(s):
    r_usd = _number(s, "r_usd")
    r_e, rf_zar, rf_usd = _number(s, "r_e"), _number(s, "rf_zar"), _number(s, "rf_usd")
    expected = (1 + r_e) * (1 + rf_usd) / (1 + rf_zar) - 1
    expect.true(abs(r_usd - expected) < 1e-9, "`r_usd` should be (1 + r_e) times (1 + rf_usd) / (1 + rf_zar), minus 1")
