import ast
import csv
import time

import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect, short

FUNDS = ["KCF", "OBA", "TGF", "WSB", "FGE", "CPIT"]
BUCKETS = ["uk_equity", "overseas_equity", "government_bonds", "corporate_bonds", "property", "cash"]


def reference_A(funds=FUNDS, buckets=BUCKETS):
    with open("fund_exposures.csv", encoding="utf-8", newline="") as handle:
        rows = {row["fund_id"]: row for row in csv.DictReader(handle)}
    return np.array([[float(rows[f][b]) for f in funds] for b in buckets])


def targets():
    with open("planning_targets.csv", encoding="utf-8", newline="") as handle:
        return np.array([[float(row[b]) for b in BUCKETS] for row in csv.DictReader(handle)])


def dev_solve_all(A, B):
    W = np.zeros((len(B), A.shape[1]))
    for i, b in enumerate(B):
        W[i] = np.linalg.inv(A) @ b
    return W


def weights(s, A, B, what):
    W = s.call("solve_all", A, B)
    W = np.asarray(W, dtype=float) if W is not None else None
    if W is None or W.shape != (B.shape[0], A.shape[1]):
        raise CheckFailed(f"`{what}` should have shape {(B.shape[0], A.shape[1])}, one row per portfolio, but gave {short(W)}.")
    return W


@check(
    "exposure_matrix: exposures in rows, funds in columns, in the orders given",
    concept="la.linear_systems",
    feedback="A w must give a portfolio's exposures, so the rows of A are exposures and its columns are funds: the "
    "transpose of the table as it is stored, one row per fund. Select the funds and buckets in the orders you are given.",
)
def matrix(s):
    found = s.call("exposure_matrix", pd.read_csv("fund_exposures.csv"), FUNDS, BUCKETS)
    expect.true(isinstance(found, np.ndarray), f"`exposure_matrix(...)` should give a NumPy array, not {type(found).__name__}.")
    expect.true(found.shape == (6, 6) and np.allclose(found, reference_A()), "`exposure_matrix(exposures, funds, buckets)` "
                "should have one row per exposure and one column per fund: row 4 is property, column 5 is CPIT.")
    order = ["CPIT", "KCF", "WSB"]
    found = s.call("exposure_matrix", pd.read_csv("fund_exposures.csv"), order, ["cash", "property"])
    expect.true(np.asarray(found).shape == (2, 3) and np.allclose(found, reference_A(order, ["cash", "property"])),
                "`exposure_matrix` should follow the orders of `funds` and `buckets` it is given, for any subset.")


@check(
    "solve_all: every portfolio's weights, the same as Dev's to rounding",
    concept="la.lu_qr",
    feedback="Solve A W' = B' for all the targets at once: targets arrive one per row, solvers want one per column, so "
    "transpose on the way in and on the way out. The answers should match Dev's to about 1e-14: rounding, summed "
    "in another order.",
)
def same_weights(s):
    A, B = reference_A(), targets()
    W = weights(s, A, B, "solve_all(A, targets)")
    gap = float(np.abs(W - dev_solve_all(A, B)).max())
    expect.true(gap < 1e-12, f"`solve_all` differs from Dev's weights by {gap:.3g}, far more than rounding.")
    expect.true(float(np.abs(A @ W.T - B.T).max()) < 1e-14, "The weights from `solve_all` do not reproduce the targets.")


@check(
    "solve_all: at least five times faster than Dev's loop",
    category="efficiency",
    concept="la.lu_qr",
    feedback="Factorise once and solve for every portfolio in the same call. A Python loop over the portfolios, "
    "with or without an inverse inside, pays the library's overhead three hundred times.",
)
def faster(s):
    A, B = reference_A(), targets()
    s.call("solve_all", A, B)
    mine = s.seconds("solve_all", A, B)
    best = float("inf")
    for _ in range(3):
        start = time.perf_counter()
        dev_solve_all(A, B)
        best = min(best, time.perf_counter() - start)
    expect.true(mine * 5 <= best, f"`solve_all` took {mine * 1e3:.3f} ms against {best * 1e3:.3f} ms for Dev's loop: "
                f"{best / mine:.1f} times faster, and Naledi asked for at least five.")


@check(
    "solve_all never inverts",
    category="quality",
    concept="la.linear_systems",
    feedback="The firm's rule since B1.3: solve, never invert. An inverse costs three times a factorisation and adds "
    "rounding error that substitution avoids.",
)
def no_inverse(s):
    node = s.function_node("solve_all")
    if node is None:
        raise CheckFailed("I could not find a function called `solve_all`.")
    used = {n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)} & {"inv", "pinv"}
    expect.true(not used, f"`solve_all` calls {', '.join(sorted(used))}.")


@check(
    "solve_all refuses a matrix that cannot give a unique answer",
    category="edge",
    concept="la.conditioning",
    feedback="A non-square matrix, one that NumPy reports singular, and one whose condition number exceeds 1e12 "
    "must all raise ValueError. Two identical funds make the matrix singular, whatever rounding does to it.",
)
def refuses(s):
    A, B = reference_A(), targets()
    twin = A.copy()
    twin[:, 1] = twin[:, 0]
    expect.raises(ValueError, s.fn("solve_all"), twin, B[:5].copy(), what="solve_all(A with two identical funds, targets)")
    expect.raises(ValueError, s.fn("solve_all"), A[:, :5].copy(), B[:5].copy(), what="solve_all(A with only five funds, targets)")
    zero = A.copy()
    zero[:, 2] = 0.0
    expect.raises(ValueError, s.fn("solve_all"), zero, B[:5].copy(), what="solve_all(A with a fund of no exposures, targets)")


@check(
    "max_residuals: each portfolio's largest miss, without a loop",
    concept="ds.numpy_vectorisation",
    feedback="`W @ A.T` gives every portfolio's exposures at once, one row per portfolio; subtract the targets, take "
    "absolute values, and the largest in each row (`axis=1`).",
)
def residuals(s):
    A, B = reference_A(), targets()
    W = dev_solve_all(A, B) + 1e-6 * np.arange(6)
    found = s.call("max_residuals", A, B, W)
    found = np.asarray(found, dtype=float)
    expected = np.abs(W @ A.T - B).max(axis=1)
    expect.true(found.shape == (300,), f"`max_residuals(A, targets, W)` should have shape (300,), not {found.shape}.")
    expect.true(np.allclose(found, expected, rtol=1e-12, atol=1e-18), "`max_residuals` gives the wrong largest miss for some portfolio.")
    looped = s.uses_loop(within="max_residuals") or s.uses_comprehension(within="max_residuals")
    expect.true(not looped, "`max_residuals` loops over the portfolios in Python; compute every portfolio at once.")


@check(
    "benchmark: warms up, repeats, and returns the median",
    category="numerical",
    concept="ds.benchmarking",
    feedback="Call the function `warmup` times without timing it, then `repeats` times with `time.perf_counter` "
    "around each call, and return the median of those times only. The mean is pulled up by one slow run, and "
    "the warm-up is often the slowest of all.",
)
def median_of_runs(s):
    # A pretend clock: each call of `slow` advances it by the next planned duration, so the answer is exact.
    plan = [0.30, 0.010, 0.010, 0.015, 0.015, 0.020, 0.150, 0.150]
    clock = [100.0]
    calls = []

    def fake_perf_counter():
        return clock[0]

    def slow():
        calls.append(1)
        clock[0] += plan[min(len(calls), len(plan)) - 1]

    real = time.perf_counter
    saved = s.ns.get("perf_counter")
    time.perf_counter = fake_perf_counter
    if saved is not None:
        s.ns["perf_counter"] = fake_perf_counter
    try:
        found = s.fn("benchmark")(slow)
    finally:
        time.perf_counter = real
        if saved is not None:
            s.ns["perf_counter"] = saved
    expect.equal(len(calls), 8, what="the number of calls benchmark(fn) made with warmup=1 and repeats=7")
    expect.true(isinstance(found, (int, float)) and abs(float(found) - 0.015) < 1e-9,
                f"`benchmark` returned {short(found)} for runs that took 0.30 seconds (the warm-up), then 0.010, 0.010, "
                "0.015, 0.015, 0.020, 0.150 and 0.150. The median of the seven timed runs is 0.015.")
    clock[0], calls[:] = 100.0, []
    plan[:] = [0.010, 0.020, 0.030, 0.040, 0.050]
    time.perf_counter = fake_perf_counter
    if saved is not None:
        s.ns["perf_counter"] = fake_perf_counter
    try:
        found = s.fn("benchmark")(slow, repeats=3, warmup=2)
    finally:
        time.perf_counter = real
        if saved is not None:
            s.ns["perf_counter"] = saved
    expect.equal(len(calls), 5, what="the number of calls benchmark(fn, repeats=3, warmup=2) made")
    expect.true(abs(float(found) - 0.040) < 1e-9, f"`benchmark(fn, repeats=3, warmup=2)` returned {short(found)}; "
                "with two untimed warm-ups and timed runs of 0.030, 0.040 and 0.050 seconds the median is 0.040.")
