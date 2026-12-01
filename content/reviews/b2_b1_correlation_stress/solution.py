SD1, SD2, RHO = 0.15, 0.10, 0.3


def min_variance_two(sd1, sd2, rho):
    """(w1, variance) from the Lagrange conditions: equal marginal variances and a budget of one."""
    cov = rho * sd1 * sd2
    spread = sd1**2 + sd2**2 - 2 * cov
    return (sd2**2 - cov) / spread, (sd1**2 * sd2**2 - cov**2) / spread


def slope_by_resolving(sd1, sd2, rho, h):
    """Re-solve either side of rho: the weights move too."""
    return (min_variance_two(sd1, sd2, rho + h)[1] - min_variance_two(sd1, sd2, rho - h)[1]) / (2 * h)


def slope_at_fixed_weights(sd1, sd2, rho):
    """Only the covariance term depends on rho: its partial derivative is 2 w1 w2 sd1 sd2 (the envelope theorem)."""
    w1 = min_variance_two(sd1, sd2, rho)[0]
    return 2 * w1 * (1 - w1) * sd1 * sd2


print(min_variance_two(SD1, SD2, RHO), slope_by_resolving(SD1, SD2, RHO, 1e-5), slope_at_fixed_weights(SD1, SD2, RHO))
