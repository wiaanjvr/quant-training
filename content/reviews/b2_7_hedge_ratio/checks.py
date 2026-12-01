from qcheck import check, expect

VAR_F, COV = 0.000036, 0.0000306


@check("variance_slope: the derivative of the hedged variance", concept="calc.gradient_descent",
       feedback="The hedged variance is var_s - 2 h cov + h^2 var_f; its derivative in h is -2 cov + 2 h var_f. The "
       "exposure's own variance does not change with h.")
def slope(s):
    for h in (0.0, 0.85, 1.4):
        expect.close(s.call("variance_slope", h, COV, VAR_F), -2 * COV + 2 * h * VAR_F, kind="closed_form",
                     what=f"variance_slope({h}, 0.0000306, 0.000036)")


@check("stable_rate and one_step_rate from the curvature", concept="calc.learning_rate",
       feedback="The curvature is a = 2 var_f. One step multiplies the distance to the minimum by 1 - rate a: it lands "
       "when the rate is 1 / a and diverges when the rate is above 2 / a.")
def rates(s):
    for var_f in (VAR_F, 0.0004):
        expect.close(s.call("stable_rate", var_f), 1 / var_f, kind="closed_form", what=f"stable_rate({var_f})")
        expect.close(s.call("one_step_rate", var_f), 1 / (2 * var_f), kind="closed_form", what=f"one_step_rate({var_f})")


@check("descend: one step lands, a tiny rate crawls, a large one diverges", concept="calc.learning_rate",
       feedback="Each step is h = h - rate * slope. From any start the one-step rate reaches cov / var_f = 0.85 at once; "
       "a rate of 10 moves h only 0.072% of the remaining way per step; 30,000 overshoots by more each time.")
def paths(s):
    best = COV / VAR_F
    expect.close(s.call("descend", 2.0, 1 / (2 * VAR_F), COV, VAR_F, 1), best, kind="closed_form", what="descend(2.0, one_step_rate, ..., 1)")
    expect.close(s.call("descend", 0.0, 10.0, COV, VAR_F, 100), best * (1 - (1 - 10 * 2 * VAR_F) ** 100), kind="closed_form",
                 what="descend(0.0, 10, ..., 100)")
    far = s.call("descend", 0.0, 30_000.0, COV, VAR_F, 20)
    expect.close(far, best * (1 - (1 - 30_000 * 2 * VAR_F) ** 20), kind="closed_form", what="descend(0.0, 30000, ..., 20)")
