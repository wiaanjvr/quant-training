import math

from qcheck import check, expect


def reference(v_sd, rho, within):
    v = v_sd**2
    c = rho * v
    n = 1
    while math.sqrt(v / n + (1 - 1 / n) * c) > math.sqrt(c) + within + 1e-15:
        n += 1
    return n


@check("Camille's example", concept="port.diversification",
       feedback="Portfolio variance with n equal shares: v / n + (1 - 1/n) c, with c = correlation x v. The limit is sqrt(c).")
def example(s):
    s.expect_call("shares_needed", 0.30, 0.20, 0.01, returns=reference(0.30, 0.20, 0.01))


@check("Other markets and tolerances", concept="port.diversification",
       feedback="Count up from one share, or solve the inequality for n and round up.")
def others(s):
    for args in ((0.25, 0.35, 0.005), (0.40, 0.10, 0.02), (0.30, 0.20, 0.002)):
        s.expect_call("shares_needed", *args, returns=reference(*args))


@check("Perfect correlation: one share is as good as any number", category="edge", concept="port.systematic_idiosyncratic",
       feedback="With correlation one, all risk is shared and the limit is the single-share volatility.")
def perfect(s):
    s.expect_call("shares_needed", 0.30, 1.0, 0.01, returns=1)
