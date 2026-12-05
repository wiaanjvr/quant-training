# Explore: one government curve, bootstrapped. Nothing here is graded.
import numpy as np
import pandas as pd

curves = pd.read_csv("yield_curves.csv")
BASIS = {"USD": 360, "EUR": 360, "GBP": 365, "ZAR": 365}
FREQUENCY = {"USD": 2, "GBP": 2, "ZAR": 2, "EUR": 1}

currency = "USD"
day = "2026-10-30"

rows = curves[(curves["date"] == day) & (curves["currency"] == currency)]
quotes = dict(zip(rows["tenor"], rows["yield"]))
per_year, basis = FREQUENCY[currency], BASIS[currency]

# money-market points, then par bonds date by date
factors = {t: 1 / (1 + quotes[k] * t * 365 / basis) for k, t in (("3M", 0.25), ("6M", 0.5))}
grid = [k / per_year for k in range(1, 30 * per_year + 1)]
for n, t in enumerate(grid, start=1):
    if t < 1:
        continue
    c = float(np.interp(t, [1, 2, 5, 10, 30], [quotes[k] for k in ("1Y", "2Y", "5Y", "10Y", "30Y")])) / per_year
    factors[t] = (1 - c * sum(factors[u] for u in grid[: n - 1])) / (1 + c)

times = np.array(sorted(factors))
dfs = np.array([factors[t] for t in times])


def discount(t):
    """Log-linear interpolation of the discount factors, with P(0) = 1."""
    return float(np.exp(np.interp(t, np.concatenate([[0.0], times]), np.concatenate([[0.0], np.log(dfs)]))))


def forward(t1, t2):
    """Continuously compounded forward rate from t1 to t2."""
    return np.log(discount(t1) / discount(t2)) / (t2 - t1)


print(f"{currency} on {day}: {len(times)} discount factors; 10Y minus 3M = {(quotes['10Y'] - quotes['3M']) * 1e4:.1f} bp")
for t in (0.25, 0.5, 1, 2, 5, 10, 30):
    print(f"  t = {t:>5}: P = {discount(t):.6f}, zero = {-np.log(discount(t)) / t:.4%}")
print(f"forwards: 1y1y {forward(1, 2):.4%}, 5y5y {forward(5, 10):.4%}, 10y20y {forward(10, 30):.4%}")
