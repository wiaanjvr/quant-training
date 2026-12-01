# Explore: the foundation's five dividends. Nothing here is graded.
from itertools import product

import numpy as np

tickers = ["FLM", "CFA", "QWL", "GWC", "LWO"]
probs = np.array([0.04, 0.09, 0.06, 0.11, 0.05])     # research's estimates of a cut this year

exact = 1 - np.prod(1 - probs)                        # at least one cut, if the cuts are unconnected
lower, upper = probs.max(), min(1.0, probs.sum())     # what the axioms allow, whatever the connection

seed = 20261201
n = 1_000
rng = np.random.default_rng(seed)
cuts = rng.random((n, 5)) < probs                     # one row per simulated year, one column per holding
estimate = cuts.any(axis=1).mean()

print(f"Exact, if the cuts are unconnected: {exact:.4f}")
print(f"Simulated from {n:,} years (seed {seed}): {estimate:.4f}")
print(f"Possible whatever the connection: {lower:.2f} to {upper:.2f}")
