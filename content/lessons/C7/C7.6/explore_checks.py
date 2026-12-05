import numpy as np

from qcheck import check, expect


@check("call_strike set to 40")
def e1(s):
    expect.true(s.var("call_strike") == 40.0, "Set call_strike = 40.0 and run again.")


@check("equal_strikes computed")
def e2(s):
    values = np.asarray(s.var("equal_strikes"), dtype=float)
    expect.true(values.size > 1 and np.allclose(values, 38.0), "equal_strikes should hold the value at every price in `prices`, 38 each time.")


@check("parity_put computed")
def e3(s):
    expect.close(s.var("parity_put"), 13.50 - 38.07 + 32 * np.exp(-0.025135 * 731 / 365), tol=0.001, what="parity_put")


@check("put_breakeven computed")
def e4(s):
    expect.close(s.var("put_breakeven"), 44.75, tol=0.001, what="put_breakeven")
