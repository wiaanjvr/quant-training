import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from juniper_model import NOTE, PRICE, value_per_share


def draw_inputs(n, rng):
    """n joint draws of the five inputs from Tobias's view, one row each."""
    ...


def simulate_values(n, rng):
    """n values per share: the model applied to draw_inputs(n, rng)."""
    ...


print(PRICE, value_per_share(**NOTE))
