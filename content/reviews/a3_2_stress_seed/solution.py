import numpy as np


def worst_days(seed, scenarios, days, vol):
    """Each simulated scenario's worst daily return, reproducible from seed. Shape (scenarios,)."""
    rng = np.random.default_rng(seed)  # a generator of its own, created from the seed on every call
    returns = rng.normal(0.0, vol, size=(days, scenarios))
    return returns.min(axis=0)
