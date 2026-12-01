VAR_F = 0.000036     # variance of the hedge's daily return
COV = 0.0000306      # covariance of the hedge with the exposure


def variance_slope(h, cov, var_f):
    """d/dh of the hedged variance."""
    ...


def stable_rate(var_f):
    """The learning rate above which gradient descent diverges."""
    ...


def one_step_rate(var_f):
    """The learning rate that reaches the minimum in one step."""
    ...


def descend(h0, rate, cov, var_f, steps):
    """h after `steps` steps of gradient descent from h0."""
    ...
