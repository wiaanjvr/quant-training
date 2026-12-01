import numpy as np


def buy_limit(values, margin, tick):
    """Highest price on the tick that keeps a margin of safety of `margin` below the median value."""
    ...


print(buy_limit(np.array([80.0, 96.0, 104.0, 130.0]), 0.25, 0.05))
