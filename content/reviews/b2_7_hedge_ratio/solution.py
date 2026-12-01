VAR_F = 0.000036     # variance of the hedge's daily return
COV = 0.0000306      # covariance of the hedge with the exposure


def variance_slope(h, cov, var_f):
    """d/dh of var_s - 2 h cov + h^2 var_f: the variance of the exposure does not depend on h."""
    return -2 * cov + 2 * h * var_f


def stable_rate(var_f):
    """The curvature is a = 2 var_f; a step multiplies the error by 1 - rate a, which diverges above 2 / a."""
    return 2 / (2 * var_f)


def one_step_rate(var_f):
    """At rate 1 / a the factor 1 - rate a is zero: the first step lands on the minimum."""
    return 1 / (2 * var_f)


def descend(h0, rate, cov, var_f, steps):
    """Plain gradient descent on the hedged variance."""
    h = h0
    for _ in range(steps):
        h = h - rate * variance_slope(h, cov, var_f)
    return h


print(stable_rate(VAR_F), one_step_rate(VAR_F), descend(0.0, one_step_rate(VAR_F), COV, VAR_F, 1), descend(0.0, 10, COV, VAR_F, 100))
