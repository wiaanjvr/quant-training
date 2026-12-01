import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from juniper_model import NOTE, PRICE, value_per_share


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


rng = np.random.default_rng(20261201)
values = simulate_values(20_000, rng)
p10, p50, p90 = np.percentile(values, [10, 50, 90])
print(f"10th {p10:.1f}, median {p50:.1f}, 90th {p90:.1f}; mean {values.mean():.1f}")
print(f"Below the price of {PRICE}: {(values < PRICE).mean():.1%}")

fig, ax = plt.subplots(figsize=(8, 4))
sns.histplot(values, bins=80, ax=ax)
ax.axvline(PRICE, color="black", linestyle="--", label=f"price {PRICE}")
ax.axvline(value_per_share(**NOTE), color="firebrick", label="the note's 147.32")
ax.set_xlabel("Value per share (USD)")
ax.set_title("Juniper Foods: values on Tobias's view of the five inputs")
ax.legend()
