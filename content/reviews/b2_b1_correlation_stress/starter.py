SD1, SD2, RHO = 0.15, 0.10, 0.3


def min_variance_two(sd1, sd2, rho):
    """(w1, variance) of the two-asset minimum-variance portfolio."""
    ...


def slope_by_resolving(sd1, sd2, rho, h):
    """Central-difference derivative of the minimum variance with respect to rho, re-solving each time."""
    ...


def slope_at_fixed_weights(sd1, sd2, rho):
    """d(variance)/d(rho) with the weights held at their optimal values."""
    ...
