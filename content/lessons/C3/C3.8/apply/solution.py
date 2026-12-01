import pandas as pd
from scipy.optimize import brentq

from aldermoor_model import BASE, PRICE, value_per_share


def tornado(model, base, ranges):
    """One-way sensitivities: the model's value with each driver at its low and high input, the others at
    base, ranked by the swing between the two values."""
    rows = {}
    for driver, (low, high) in ranges.items():
        low_value = model({**base, driver: low})
        high_value = model({**base, driver: high})
        rows[driver] = {"low_value": low_value, "high_value": high_value, "swing": abs(high_value - low_value)}
    table = pd.DataFrame.from_dict(rows, orient="index")[["low_value", "high_value", "swing"]]
    return table.sort_values("swing", ascending=False)


def break_even(model, base, driver, price, low, high):
    """The value of `driver` between `low` and `high` at which the model's value equals `price`."""
    def gap(x):
        return model({**base, driver: x}) - price

    if gap(low) * gap(high) > 0:
        raise ValueError(f"{driver} does not take the value to {price} between {low} and {high}")
    return brentq(gap, low, high)


RANGES = {
    "growth": (0.03, 0.09),
    "ebitda_margin": (0.20, 0.25),
    "capex_pct": (0.035, 0.055),
    "wacc": (0.075, 0.095),
    "terminal_growth": (0.02, 0.04),
}

print(tornado(value_per_share, BASE, RANGES).round(2))
print(f"Break-even WACC: {break_even(value_per_share, BASE, 'wacc', PRICE, 0.07, 0.12):.2%}")
print(f"Break-even EBITDA margin: {break_even(value_per_share, BASE, 'ebitda_margin', PRICE, 0.10, 0.25):.2%}")
