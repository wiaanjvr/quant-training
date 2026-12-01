# Explore: averages that settle, and averages that do not. Nothing here is graded.
import numpy as np

rng = np.random.default_rng(20261201)
n = 1_000

draws = rng.normal(0.05, 0.15, n)                 # a year's return, drawn n times
running = np.cumsum(draws) / np.arange(1, n + 1)  # the average after 1, 2, ..., n draws

for k in (10, 100, 1_000):
    if k <= n:
        print(f"after {k:>7,} draws: {running[k - 1]:.4f}")
