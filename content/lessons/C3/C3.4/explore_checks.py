from qcheck import check, expect


def _number(s, name):
    value = s.var(name)
    expect.true(isinstance(value, (int, float)) and not isinstance(value, bool), f"`{name}` should be a number")
    return float(value)


@check("a lower margin")
def e1(s):
    expect.true(abs(_number(s, "ebitda_margin") - 0.165) < 1e-12, "set `ebitda_margin` to 0.165")
    expect.true(s.error is None, "run the code without errors")


@check("the habitual nine per cent")
def e2(s):
    expect.true(abs(_number(s, "wacc") - 0.09) < 1e-12, "set `wacc` to 0.09")
    expect.true(s.error is None, "run the code without errors")


@check("mid-year discounting")
def e3(s):
    timing = s.var("timing")
    try:
        values = [float(v) for v in timing]
    except TypeError:
        values = []
    expect.true(values == [0.5, 1.5, 2.5, 3.5, 4.5], "set `timing` to `years - 0.5`")
    expect.true(s.error is None, "run the code without errors")
