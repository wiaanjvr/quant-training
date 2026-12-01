# What the price already assumes: write price_in_distribution and reverse_dcf to Camille's specification.
# Research's simulation from the last task is below; use it as it is.

import numpy as np
import pandas as pd
from scipy.optimize import brentq

from juniper_model import PRICE, value_per_share


def draw_inputs(n, rng):
    """n joint draws of the five inputs from Tobias's view, one row each. Draws only from `rng`."""
    return pd.DataFrame({
        "growth": rng.normal(0.07, 0.02, n),
        "ebitda_margin": rng.normal(0.175, 0.012, n),
        "capex_pct": rng.uniform(0.035, 0.05, n),
        "wacc": rng.uniform(0.06, 0.08, n),
        "terminal_growth": rng.uniform(0.02, 0.035, n),
    })


def simulate_values(n, rng):
    """n values per share: the model applied to draw_inputs(n, rng)."""
    inputs = draw_inputs(n, rng)
    return np.asarray(value_per_share(**inputs))

