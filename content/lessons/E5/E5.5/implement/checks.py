import math
from qcheck import check, expect

@check("The mean and pass state are exact", concept="prod.claim_verification", feedback="Validate the items first, calculate the arithmetic mean and compare it with the threshold; keep count and review state separate.")
def mean_pass(s):
    got = s.call("implement_e5_5", [0.9, 0.8, 0.85], threshold=0.8)
    expect.close(got["score"], 0.85, kind="closed_form", what="score")
    expect.true(got["passed"] is True, "The score 0.85 meets a threshold of 0.8.")
    expect.equal(got["count"], 3, what="count")

@check("Review is required below the threshold", concept="prod.numeric_verification", feedback="A below-threshold result must remain visible and set review_required; it must not be silently promoted.")
def below(s):
    got = s.call("implement_e5_5", [0.4, 0.6], threshold=0.8)
    expect.true(got["passed"] is False, "The mean 0.5 is below 0.8.")
    expect.true(got["review_required"] is True, "Failed checks require review.")

@check("Small samples require review", category="edge", concept="prod.uncertainty_communication", feedback="A small but passing sample must still trigger review; item count is a separate reliability control.")
def small(s):
    got = s.call("implement_e5_5", [0.9], threshold=0.8)
    expect.true(got["passed"] is True, "A sample of one at 0.9 passes the threshold.")
    expect.true(got["review_required"] is True, "A one-item sample is not enough for production release.")

@check("Empty input is rejected", category="edge", concept="prod.claim_verification", feedback="There is no mean for an empty list, so reject the input instead of inventing a score.")
def empty(s):
    expect.raises(ValueError, s.fn("implement_e5_5"), [])

@check("Invalid and non-finite values are rejected", category="edge", concept="prod.numeric_verification", feedback="Reject strings, booleans and non-finite numbers before calculating or releasing a result.")
def invalid(s):
    expect.raises(ValueError, s.fn("implement_e5_5"), [0.5, float("nan")])
    expect.raises(ValueError, s.fn("implement_e5_5"), [True, 0.5])
    expect.raises(ValueError, s.fn("implement_e5_5"), [0.5], threshold=1.2)
