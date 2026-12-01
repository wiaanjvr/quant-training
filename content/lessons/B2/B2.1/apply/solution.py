# A savings plan at zero per cent: plan_value and rate_for_target, to Camille's specification.
import numpy as np
from scipy.optimize import brentq


def plan_value(payment, rate, years, m):
    """Value straight after the last payment of `payment` at the end of each of m * years periods.

    Continuous at a 0% rate (the limit is the total paid in) and accurate near it: expm1 and log1p compute
    (1 + r/m)^n - 1 without subtracting two nearly equal numbers. `rate` may be an array."""
    rates = np.asarray(rate, dtype=float)
    if np.any(rates <= -m):
        raise ValueError(f"rates at or below {-m} are outside the domain")
    periods = m * years
    per_period = rates / m
    growth = np.expm1(periods * np.log1p(per_period))          # (1 + r/m)^n - 1
    safe = np.where(per_period == 0, 1.0, per_period)          # never divide by zero
    factor = np.where(per_period == 0, periods, growth / safe)  # n at a 0% rate: the limit
    return payment * factor


def rate_for_target(payment, target, years, m):
    """The annual rate between -50% and +50% at which the plan is worth `target`."""
    low, high = -0.5, 0.5
    gap = lambda r: float(plan_value(payment, r, years, m)) - target   # continuous and increasing in r
    if gap(low) > 0 or gap(high) < 0:
        raise ValueError(f"no rate between {low:.0%} and {high:.0%} turns the plan into {target:,.2f}")
    return brentq(gap, low, high, xtol=1e-12)


for rate in (-0.005, 0.0, 1e-9, 0.04):
    print(f"GBP 500 a month for ten years at {rate:.7%}: GBP {float(plan_value(500, rate, 10, 12)):,.2f}")
print(f"Rate that reaches GBP 80,000: {rate_for_target(500, 80_000, 10, 12):.4%}")
