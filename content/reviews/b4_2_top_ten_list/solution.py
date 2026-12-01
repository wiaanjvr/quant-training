import numpy as np


def top_decile(n_funds, tracking_error, rng):
    """Average active return of the top tenth by year one, in year one and in year two, with no skill."""
    active = tracking_error * rng.standard_normal((n_funds, 2))
    top = np.argsort(active[:, 0])[-int(n_funds * 0.1):]
    return float(active[top, 0].mean()), float(active[top, 1].mean())


print(top_decile(10_000, 0.05, np.random.default_rng(20261201)))
