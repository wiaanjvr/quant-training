from qcheck import check, expect

PRICE = 65.26


def _number(s, name):
    value = s.var(name)
    expect.true(isinstance(value, (int, float)) and not isinstance(value, bool), f"`{name}` should be a number")
    return float(value)


@check("growth close to the required return")
def e1(s):
    growth = _number(s, "growth")
    expect.true(abs(growth - 0.06) < 1e-9, "set `growth` to 0.06")
    expect.true(s.error is None, "run the code without errors")
    expect.true(isinstance(s.var("gordon"), float), "`gordon` should still be computed")


@check("growth at or above the required return")
def e2(s):
    if s.error is not None:
        expect.true(s.error["type"] == "ZeroDivisionError", "set `growth` equal to `rate` and run")
        return
    growth, rate = _number(s, "growth"), _number(s, "rate")
    expect.true(growth > rate and _number(s, "gordon") < 0, "set `growth` equal to or above `rate` and run")


@check("the growth the price implies")
def e3(s):
    implied = _number(s, "implied")
    dividend, rate = _number(s, "last_dividend"), _number(s, "rate")
    expect.true(implied < rate, "`implied` should be below the required return")
    value = dividend * (1 + implied) / (rate - implied)
    expect.true(abs(value - PRICE) < 0.01, "at `implied`, the Gordon value should equal the price of 65.26")
