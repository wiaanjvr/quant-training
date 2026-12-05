import math

from qcheck import check, expect


@check("The family's put from the broker's call", concept="deriv.put_call_parity",
       feedback="P = C - S e^{-qT} + K e^{-rT}: the call less a forward struck at K, which a call and a short put replicate.")
def family(s):
    s.expect_call("put_from_call", 82.40, 1139.57, 1100.0, 0.03361, 0.5,
                  returns=82.40 - 1139.57 + 1100.0 * math.exp(-0.03361 * 0.5), tol=1e-9)


@check("At the forward, the call and the put cost the same", concept="deriv.put_call_parity",
       feedback="When K = F = S e^{(r - q)T}, S e^{-qT} - K e^{-rT} is zero, so parity says C = P.")
def at_forward(s):
    forward = 100.0 * math.exp((0.04 - 0.01) * 2.0)
    s.expect_call("put_from_call", 9.75, 100.0, forward, 0.04, 2.0, income=0.01, returns=9.75, tol=1e-9)


@check("A dividend yield makes the put dearer", category="edge", concept="deriv.put_call_parity",
       feedback="Income lowers the forward, S e^{(r - q)T}, so the spot term is discounted at the income yield: e^{-qT}.")
def income(s):
    s.expect_call("put_from_call", 12.0, 50.0, 55.0, 0.03, 1.5, income=0.025,
                  returns=12.0 - 50.0 * math.exp(-0.025 * 1.5) + 55.0 * math.exp(-0.03 * 1.5), tol=1e-9)
