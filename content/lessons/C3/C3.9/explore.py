# Explore: Juniper Foods as a distribution of values rather than one number.
# Nothing here is graded.

import numpy as np

from juniper_model import NOTE, PRICE, value_per_share

seed = 20261201
n = 20_000
rho = 0.0              # correlation between revenue growth and EBITDA margin

rng = np.random.default_rng(seed)
z_growth, z_other = rng.standard_normal((2, n))
z_margin = rho * z_growth + np.sqrt(1 - rho**2) * z_other   # standard normal, correlation rho with z_growth
growth = 0.07 + 0.02 * z_growth
margin = 0.175 + 0.012 * z_margin
capex = rng.uniform(0.035, 0.05, n)
wacc = rng.uniform(0.06, 0.08, n)
terminal_growth = rng.uniform(0.02, 0.035, n)

values = value_per_share(growth, margin, capex, wacc, terminal_growth)

p10, p50, p90 = np.percentile(values, [10, 50, 90])
print(f"10th, 50th and 90th percentiles: {p10:.1f}  {p50:.1f}  {p90:.1f}  (width {p90 - p10:.1f})")
print(f"Share of values below the price of {PRICE}: {(values < PRICE).mean():.3f}")
print(f"Share of values below the note's 147.32:  {(values < value_per_share(**NOTE)).mean():.3f}")
