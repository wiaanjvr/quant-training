# Explore: one factorisation for 300 portfolios, and what lstsq does. Nothing here is graded.
import statistics
import time

import numpy as np
import pandas as pd

exposures = pd.read_csv("fund_exposures.csv").set_index("fund_id")
buckets = ["uk_equity", "overseas_equity", "government_bonds", "corporate_bonds", "property", "cash"]
A = exposures[buckets].to_numpy().T                        # (6 exposures, 6 funds)
targets = pd.read_csv("planning_targets.csv")
B = targets[buckets].to_numpy()                            # (300 portfolios, 6 exposures)


def dev_solve_all(A, B):
    """Dev's script: one inverse per portfolio."""
    W = np.zeros((len(B), A.shape[1]))
    for i, b in enumerate(B):
        W[i] = np.linalg.inv(A) @ b
    return W


def benchmark(fn, *args, repeats=7, warmup=1):
    """Median wall time of fn(*args), after a warm-up run (A3.12)."""
    for _ in range(warmup):
        fn(*args)
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        fn(*args)
        times.append(time.perf_counter() - start)
    return statistics.median(times)


W_dev = dev_solve_all(A, B)
print("condition number of A:", round(float(np.linalg.cond(A)), 1))
print("first portfolio's fund weights:", dict(zip(exposures.index, W_dev[0].round(4))))

# Tobias's regression: Halberd Active Equity on an intercept, the Meridian ETF and the bond ETF.
navs = pd.read_csv("fund_prices.csv").pivot(index="date", columns="fund_id", values="nav").pct_change(fill_method=None).iloc[1:]
X = np.column_stack([np.ones(len(navs)), navs["MWEI"], navs["SGBE"]])     # (782, 3)
y = navs["HAEF"].to_numpy()
beta, *_ = np.linalg.lstsq(X, y, rcond=None)
print("intercept, beta to MWEI, beta to SGBE:", beta.round(4))
