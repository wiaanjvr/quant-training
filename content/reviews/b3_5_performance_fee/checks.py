from qcheck import check, expect

RETURNS = [-0.10, 0.02, 0.08, 0.15, 0.30]
PROBS = [0.15, 0.25, 0.30, 0.20, 0.10]


def fee(r, rate=0.2, hurdle=0.05):
    return rate * r - rate * hurdle if r > hurdle else 0.0


@check("The expected fee is 0.0108", concept="prob.lotus",
       feedback="Compute the fee in each scenario, then weigh each fee by its scenario's probability. The fee is zero in "
       "every scenario at or below the hurdle.")
def expected(s):
    want = round(sum(fee(r) * p for r, p in zip(RETURNS, PROBS)), 12)
    expect.close(s.call("expected_fee", RETURNS, PROBS, 0.2, 0.05), want, kind="closed_form", what="expected_fee(RETURNS, PROBS, 0.2, 0.05)")


@check("The fee at the average year is 0.0048", concept="prob.expectation",
       feedback="First the expected return, the probability-weighted sum of the returns (0.074); then the fee rule "
       "applied to that one number.")
def at_average(s):
    mean = sum(r * p for r, p in zip(RETURNS, PROBS))
    expect.close(s.call("fee_at_average", RETURNS, PROBS, 0.2, 0.05), round(fee(mean), 12), kind="closed_form",
                 what="fee_at_average(RETURNS, PROBS, 0.2, 0.05)")


@check("A hurdle no scenario reaches costs nothing", category="edge", concept="prob.lotus",
       feedback="Below the hurdle the fee is zero, not negative: use `max(r - hurdle, 0)`, so that bad years do not "
       "subtract from the fee.")
def high_hurdle(s):
    expect.close(s.call("expected_fee", RETURNS, PROBS, 0.2, 0.40), 0.0, kind="closed_form", what="expected_fee(RETURNS, PROBS, 0.2, 0.40)")
    expect.close(s.call("fee_at_average", RETURNS, PROBS, 0.2, 0.40), 0.0, kind="closed_form", what="fee_at_average(RETURNS, PROBS, 0.2, 0.40)")
