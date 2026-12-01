import numpy as np


def buy_limit(values, margin, tick):
    """Highest price on the tick that keeps a margin of safety of `margin` below the median value.

    Rounded down, so that the rounding never spends any of the margin.
    """
    if not 0 <= margin <= 1:
        raise ValueError(f"a margin of safety lies between 0 and 1, not {margin}")
    target = float(np.median(values)) * (1 - margin)
    return float(np.floor(round(target / tick, 9)) * tick)


print(buy_limit(np.array([80.0, 96.0, 104.0, 130.0]), 0.25, 0.05))
