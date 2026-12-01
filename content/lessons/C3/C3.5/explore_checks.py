from qcheck import check, expect


def _number(s, name):
    value = s.var(name)
    expect.true(isinstance(value, (int, float)) and not isinstance(value, bool), f"`{name}` should be a number")
    return float(value)


@check("an exit multiple consistent with 5% growth")
def e1(s):
    multiple = _number(s, "exit_multiple")
    tv = _number(s, "fcff_final") * (1 + _number(s, "terminal_growth")) / (_number(s, "wacc") - _number(s, "terminal_growth"))
    expect.true(abs(multiple * _number(s, "ebitda_final") - tv) / tv < 0.005,
                "set `exit_multiple` to the multiple the perpetuity method implies")


@check("ten per cent growth for ever")
def e2(s):
    expect.true(abs(_number(s, "terminal_growth") - 0.10) < 1e-12, "set `terminal_growth` to 0.10")
    expect.true(s.error is None, "run the code without errors")


@check("new capital that earns exactly its cost")
def e3(s):
    expect.true(abs(_number(s, "ronic") - _number(s, "wacc")) < 1e-12, "set `ronic` equal to `wacc`")
    expect.true(s.error is None, "run the code without errors")
