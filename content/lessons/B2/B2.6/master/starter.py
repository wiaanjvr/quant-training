# Assessment: two goals, two pots.
# Write objective, gradient, hessian, stationary_points and global_best, then CALLAHAN_BEST and SCIPY_POINT, to
# Camille's specification.
import numpy as np

CALLAHAN = {
    "s50": (0.08, 0.15),        # school pot, retirement pot
    "width": (0.015, 0.03),
    "value": (1.0, 1.5),
    "spill": 0.3,
    "trade_off": 2.0,
    "upper": (0.2, 0.3),
}
