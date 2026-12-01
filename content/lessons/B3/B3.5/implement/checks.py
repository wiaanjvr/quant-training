import numpy as np

from qcheck import check, expect, short

RELATIVES = [1.30, 1.10, 0.95, 0.78, 0.45]
PROBS = [0.25, 0.35, 0.20, 0.12, 0.08]


def payoff(r, coupon=11.0, barrier=0.70):
    """Written out case by case, as the term sheet states it."""
    return coupon + (100.0 if r >= barrier else 100.0 * r)


def weighted(values, probs):
    total = 0.0
    for v, p in zip(values, probs):
        total += v * p
    return round(total, 12)


@check("E[R] for the five scenarios is 1.0296", concept="prob.expectation",
       feedback="Multiply each value by its probability and add the products. A plain average of the five relatives "
       "treats the scenarios as equally likely, which they are not.")
def mean_relative(s):
    expect.close(s.call("expected_value", RELATIVES, PROBS), weighted(RELATIVES, PROBS), kind="closed_form",
                 what="expected_value(RELATIVES, PROBS)")


@check("expected_value rejects probabilities that are not a distribution", category="edge", concept="prob.random_variables",
       feedback="A random variable's probabilities are non-negative and add up to 1, with one per value. Anything else "
       "is a mistake in the inputs; raise ValueError rather than return a number.")
def invalid(s):
    f = s.fn("expected_value")
    expect.raises(ValueError, f, [1.0, 2.0], [0.5, 0.4], what="expected_value([1.0, 2.0], [0.5, 0.4])")
    expect.raises(ValueError, f, [1.0, 2.0], [1.2, -0.2], what="expected_value([1.0, 2.0], [1.2, -0.2])")
    expect.raises(ValueError, f, [1.0, 2.0, 3.0], [0.5, 0.5], what="expected_value(three values, two probabilities)")


@check("note_payoff: 111 at or above the barrier, 11 + 100R below it", concept="prob.random_variables",
       feedback="At or above the barrier (the barrier itself included) the note repays 100; below it, 100 times the "
       "relative. The coupon is paid in both cases.")
def payoff_values(s):
    for r in (1.30, 0.70, 0.6999, 0.45, 0.0):
        expect.close(s.call("note_payoff", r, 11.0, 0.70), payoff(r), kind="closed_form", what=f"note_payoff({r}, 11.0, 0.70)")
    expect.close(s.call("note_payoff", 0.5, 8.0, 0.60), payoff(0.5, 8.0, 0.60), kind="closed_form", what="note_payoff(0.5, 8.0, 0.60)")


@check("note_payoff works on a whole array at once", concept="ds.numpy_vectorisation",
       feedback="Use `np.where` on an array instead of an `if` on a single number, so that one call values every "
       "scenario. An `if` on an array raises 'the truth value of an array is ambiguous'.")
def vectorised(s):
    got = s.call("note_payoff", np.array(RELATIVES), 11.0, 0.70)
    expect.true(isinstance(got, np.ndarray) and got.shape == (5,),
                f"`note_payoff(np.array(RELATIVES), 11.0, 0.70)` should be an array of 5 payoffs, but it is {short(got)}.")
    expect.seq_close(list(got), [payoff(r) for r in RELATIVES], tol=1e-9, what="note_payoff(np.array(RELATIVES), 11.0, 0.70)")


@check("The expected payoff is 106.6", concept="prob.lotus",
       feedback="Weigh each scenario's payoff by that scenario's probability. You do not need the distribution of the "
       "payoff itself, only the payoff in each scenario.")
def lotus(s):
    expect.close(s.call("expected_payoff", RELATIVES, PROBS, 11.0, 0.70), weighted([payoff(r) for r in RELATIVES], PROBS),
                 kind="closed_form", what="expected_payoff(RELATIVES, PROBS, 11.0, 0.70)")


@check("The average payoff is not the payoff of the average", category="numerical", concept="prob.lotus",
       feedback="E[g(R)] and g(E[R]) differ whenever the payoff bends. If your expected payoff equals the payoff at "
       "E[R], you are valuing the central scenario instead of averaging over all five.")
def jensen(s):
    mean_payoff = s.call("expected_payoff", RELATIVES, PROBS, 11.0, 0.70)
    at_mean = float(np.asarray(s.call("note_payoff", s.call("expected_value", RELATIVES, PROBS), 11.0, 0.70)))
    expect.close(at_mean, 111.0, kind="closed_form", what="note_payoff(expected_value(RELATIVES, PROBS), 11.0, 0.70)")
    expect.true(mean_payoff < at_mean - 4, f"The expected payoff ({mean_payoff:.2f}) should be well below the payoff at E[R] ({at_mean:.2f}).")


@check("Expectation is linear", category="numerical", concept="prob.expectation",
       feedback="E[aX + b] = a E[X] + b, and E[X + Y] = E[X] + E[Y] for any X and Y. A weighted sum has both properties "
       "automatically; if these fail, your function is not computing a weighted sum.")
def linear(s):
    values = np.array(RELATIVES)
    base = s.call("expected_value", values, PROBS)
    expect.close(s.call("expected_value", 20_000 * values + 3.0, PROBS), 20_000 * base + 3.0, kind="closed_form",
                 what="expected_value(20_000 * R + 3, PROBS)")
    payoffs = np.array([payoff(r) for r in RELATIVES])
    expect.close(s.call("expected_value", payoffs + 100 * values, PROBS),
                 s.call("expected_value", payoffs, PROBS) + 100 * base, kind="closed_form",
                 what="expected_value(payoff + 100 * R, PROBS)")


@check("Loss probability at barriers of 0.70 and 0.80", concept="prob.expectation",
       feedback="A loss is a payoff below 100, which is not the same as a relative below the barrier: the coupon can "
       "make up a small fall. Add the probabilities of the scenarios whose payoff is below 100.")
def losses(s):
    expect.close(s.call("loss_probability", RELATIVES, PROBS, 11.0, 0.70), 0.08, kind="closed_form",
                 what="loss_probability(RELATIVES, PROBS, 11.0, 0.70)")
    expect.close(s.call("loss_probability", RELATIVES, PROBS, 11.0, 0.80), 0.20, kind="closed_form",
                 what="loss_probability(RELATIVES, PROBS, 11.0, 0.80)")
    expect.close(s.call("loss_probability", RELATIVES, PROBS, 11.0, 0.0), 0.0, kind="closed_form",
                 what="loss_probability(RELATIVES, PROBS, 11.0, 0.0)")
    # A high barrier: the flat scenario is below it, but its payoff of 106 is still not a loss.
    expect.close(s.call("loss_probability", RELATIVES, PROBS, 11.0, 0.96), 0.20, kind="closed_form",
                 what="loss_probability(RELATIVES, PROBS, 11.0, 0.96)")
