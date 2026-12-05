"""Figures quoted in the B5.2 review drills (b5_2_currency_shock, b5_2_fx_pairs)."""
import math

from scipy import stats

t = 4.5
p = stats.norm.sf(t)
se = math.sqrt((math.exp(t * t) * stats.norm.sf(2 * t) - p * p) / 100_000)
print(f"P(Z > 4.5) = {p:.3e}; IS se at 100,000 draws {se:.3e} ({se / p:.4f} of p); plain chance of seeing any in a "
      f"million draws {1 - (1 - p) ** 1_000_000:.3f}")
pt = stats.t.sf(t * math.sqrt(2), 4)
print(f"under a t with 4 df scaled to unit variance: {pt:.3e}, {pt / p:.0f} times the normal's")
rho = 0.6
print(f"Cholesky of a 0.6 correlation: second row [{rho}, {math.sqrt(1 - rho ** 2):.1f}]")
