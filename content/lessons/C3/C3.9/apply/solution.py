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



def price_in_distribution(values, price):
    """Percentiles of the simulated values, the share below the price, and the margin of safety
    (1 - price / median value; negative when the price is above the median)."""
    values = np.asarray(values, dtype=float)
    p10, p50, p90 = np.percentile(values, [10, 50, 90])
    return {
        "p10": float(p10),
        "p50": float(p50),
        "p90": float(p90),
        "prob_below_price": float((values < price).mean()),
        "margin_of_safety": float(1 - price / p50),
    }


def reverse_dcf(price, inputs, solve_for, low, high):
    """The value of the input `solve_for`, between low and high, at which the model's value equals price."""
    def gap(x):
        return value_per_share(**{**inputs, solve_for: x}) - price

    if gap(low) * gap(high) > 0:
        raise ValueError(f"{solve_for} does not take the value to {price} between {low} and {high}")
    return brentq(gap, low, high)


CENTRAL = {"growth": 0.07, "ebitda_margin": 0.175, "capex_pct": 0.0425, "wacc": 0.07, "terminal_growth": 0.0275}

rng = np.random.default_rng(20261201)
summary = price_in_distribution(simulate_values(20_000, rng), PRICE)
print({key: round(value, 3) for key, value in summary.items()})
for name, low, high in [("growth", 0.0, 0.3), ("wacc", 0.03, 0.12), ("ebitda_margin", 0.1, 0.4)]:
    print(f"The price implies {name} of {reverse_dcf(PRICE, CENTRAL, name, low, high):.2%}, everything else central")
