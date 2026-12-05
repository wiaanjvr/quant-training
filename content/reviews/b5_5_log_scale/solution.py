import numpy as np


def log_scale_target(log_density):
    """The log density of u = log(parameter): the parameter's log density at e^u plus the Jacobian term u."""
    return lambda u: log_density(np.exp(u)) + u


print(log_scale_target(lambda v: 2 * np.log(v) - v / 0.1)(np.log(0.2)))
