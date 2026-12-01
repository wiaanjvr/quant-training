# Naledi's planning model: exposure_matrix, solve_all, max_residuals and benchmark.
import statistics
import time

import numpy as np
import pandas as pd
import scipy.linalg


def exposure_matrix(exposures, funds, buckets):
    """A: one row per exposure, one column per fund, in the orders given."""
    return exposures.set_index("fund_id").loc[funds, buckets].to_numpy(dtype=float).T


def solve_all(A, targets):
    """Every portfolio's fund weights from one factorisation of A; refuses a matrix with no unique answer."""
    A = np.asarray(A, dtype=float)
    if A.ndim != 2 or A.shape[0] != A.shape[1]:
        raise ValueError(f"A must be square, not {A.shape}")
    if np.linalg.cond(A) > 1e12:
        raise ValueError("A is singular in all but name: the funds cannot give a unique mix")
    try:
        factors = scipy.linalg.lu_factor(A)
    except (np.linalg.LinAlgError, scipy.linalg.LinAlgError) as problem:
        raise ValueError(f"A is singular: {problem}")
    return scipy.linalg.lu_solve(factors, np.asarray(targets, dtype=float).T).T


def max_residuals(A, targets, W):
    """For each portfolio, the largest absolute entry of A w - b."""
    return np.abs(W @ A.T - targets).max(axis=1)


def benchmark(fn, *args, repeats=7, warmup=1):
    """The median of `repeats` timed calls of fn(*args), after `warmup` untimed ones (A3.12)."""
    for _ in range(warmup):
        fn(*args)
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        fn(*args)
        times.append(time.perf_counter() - start)
    return statistics.median(times)


def dev_solve_all(A, B):
    """Dev's script: one inverse per portfolio."""
    W = np.zeros((len(B), A.shape[1]))
    for i, b in enumerate(B):
        W[i] = np.linalg.inv(A) @ b
    return W


exposures = pd.read_csv("fund_exposures.csv")
targets = pd.read_csv("planning_targets.csv")
funds = list(exposures["fund_id"])
buckets = ["uk_equity", "overseas_equity", "government_bonds", "corporate_bonds", "property", "cash"]

A = exposure_matrix(exposures, funds, buckets)
B = targets[buckets].to_numpy()
W = solve_all(A, B)
W_dev = dev_solve_all(A, B)
print("condition number:", round(float(np.linalg.cond(A)), 1))
print("largest difference from Dev's weights:", float(np.abs(W - W_dev).max()))
print("largest residual, factorised:", float(max_residuals(A, B, W).max()), "| Dev's:", float(max_residuals(A, B, W_dev).max()))
print("speed-up:", round(benchmark(dev_solve_all, A, B) / benchmark(solve_all, A, B), 1))
