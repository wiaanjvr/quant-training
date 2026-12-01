import csv
import math

import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect, short

_CACHE = {}
FUNDS = ["MWEI", "MWEF", "HAEF", "SGBE", "KGLD"]
IMPOSSIBLE = np.array([[1.0, 0.9, 0.9], [0.9, 1.0, -0.5], [0.9, -0.5, 1.0]])


def returns():
    """Ingrid's sheet as a (T, 5) array with NaN where she has no return, read with csv only."""
    if "X" not in _CACHE:
        with open("stress_history.csv", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        _CACHE["X"] = np.array([[float(row[f]) if row[f] else math.nan for f in FUNDS] for row in rows])
    return _CACHE["X"].copy()


def pearson(a, b):
    a, b = a - a.mean(), b - b.mean()
    return float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum()))


def reference_stitched():
    X = returns()
    n = X.shape[1]
    C = np.eye(n)
    for i in range(n):
        for j in range(i + 1, n):
            both = ~np.isnan(X[:, i]) & ~np.isnan(X[:, j])
            C[i, j] = C[j, i] = pearson(X[both, i], X[both, j])
    return C


def reference_common():
    X = returns()
    X = X[~np.isnan(X).any(axis=1)]
    D = (X - X.mean(axis=0)) / X.std(axis=0, ddof=1)
    return D.T @ D / (len(X) - 1)


def reference_repair(C, floor=1e-6):
    values, V = np.linalg.eigh(C)
    B = (V * np.maximum(values, floor)) @ V.T
    d = np.sqrt(np.diag(B))
    return B / d[:, None] / d[None, :]


def history():
    return pd.read_csv("stress_history.csv", index_col="date")


def expect_frame(found, expected, what):
    if not isinstance(found, pd.DataFrame):
        raise CheckFailed(f"`{what}` should give a DataFrame, but it gave {short(found)} ({type(found).__name__}).")
    expect.equal(list(found.index), FUNDS, what=f"{what}.index")
    expect.equal(list(found.columns), FUNDS, what=f"{what}.columns")
    values = found.to_numpy(dtype=float)
    bad = ~np.isclose(values, expected, rtol=1e-9, atol=1e-12)
    if bad.any():
        i, j = (int(k) for k in np.argwhere(bad)[0])
        expect.close(float(values[i, j]), float(expected[i, j]), kind="closed_form", what=f"{what}.loc['{FUNDS[i]}', '{FUNDS[j]}']")


def repaired(s, C, what, **kwargs):
    found = s.call("repair_correlation", C, **kwargs)
    if not isinstance(found, np.ndarray) or found.shape != np.shape(C):
        raise CheckFailed(f"`{what}` should give a NumPy array of shape {np.shape(C)}, but gave {short(found)}.")
    return found


@check(
    "stitched_correlation: her sheet's matrix, each pair over its own days",
    concept="la.positive_definite",
    feedback="Her spreadsheet measures each pair over the days on which both funds have a return. That is what "
    "pandas' `.corr()` does by itself; filling or dropping anything first changes the matrix. Keep the funds in "
    "the order of the columns.",
)
def stitched(s):
    expected = reference_stitched()
    expect_frame(s.call("stitched_correlation", history()), expected, "stitched_correlation(history)")
    smallest = float(np.linalg.eigvalsh(expected)[0])
    expect.true(smallest < -0.01, f"(The reference stitched matrix should be indefinite; its smallest eigenvalue is {smallest:.4g}.)")


@check(
    "common_window_correlation: every pair over the same 96 days",
    concept="la.positive_definite",
    feedback="Keep only the days on which every fund has a return, then take the correlation matrix. One set of "
    "days means one dataset, whose correlation matrix cannot have a negative eigenvalue.",
)
def common(s):
    expected = reference_common()
    found = s.call("common_window_correlation", history())
    expect_frame(found, expected, "common_window_correlation(history)")
    expect.true(np.linalg.eigvalsh(found.to_numpy(dtype=float))[0] > 0,
                "The common-window matrix should have no negative eigenvalue.")


@check(
    "validate_correlation passes valid matrices, arrays or DataFrames",
    category="edge",
    concept="se.assertions",
    feedback="A valid correlation matrix must pass silently and return None. Compare floats within rounding "
    "(`np.allclose`), allow `tol` below zero for the smallest eigenvalue, and convert a DataFrame with "
    "`np.asarray` before working on it.",
)
def passes_valid(s):
    exact = reference_common()
    np.fill_diagonal(exact, 1.0)      # as pandas gives it: the hand-built product can land a hair above one
    common = pd.DataFrame(exact, index=FUNDS, columns=FUNDS)
    for C, label in [(common, "the common-window DataFrame"), (np.eye(3), "np.eye(3)"),
                     (np.array([[1.0, 1.0], [1.0, 1.0]]), "np.array([[1.0, 1.0], [1.0, 1.0]])")]:
        try:
            result = s.fn("validate_correlation")(C)
        except AssertionError as problem:
            raise CheckFailed(f"`validate_correlation({label})` raised AssertionError ({problem}), but the matrix is valid.")
        expect.true(result is None, f"`validate_correlation({label})` should return None, not {short(result)}.")


@check(
    "validate_correlation catches what Ingrid's three checks missed, and each of the three",
    concept="la.positive_definite",
    feedback="Symmetry, a unit diagonal and entries between -1 and 1 are necessary, and Ingrid's matrix has all "
    "three. The check that catches it is the smallest eigenvalue: assert that it is at least -tol. Each property "
    "needs its own assert: `np.linalg.eigvalsh` reads only one triangle, so it passes a matrix that is not "
    "symmetric, and a covariance matrix has the right eigenvalues and the wrong diagonal.",
)
def catches_ingrid(s):
    fn = s.fn("validate_correlation")
    expect.raises(AssertionError, fn, np.array([[1.0, 0.5], [0.2, 1.0]]), what="validate_correlation(np.array([[1.0, 0.5], [0.2, 1.0]]))")
    expect.raises(AssertionError, fn, np.array([[0.04, 0.01], [0.01, 0.09]]), what="validate_correlation(a covariance matrix)")
    expect.raises(AssertionError, fn, np.ones((2, 3)), what="validate_correlation(np.ones((2, 3)))")
    stitched = pd.DataFrame(reference_stitched(), index=FUNDS, columns=FUNDS)
    expect.raises(AssertionError, s.fn("validate_correlation"), stitched, what="validate_correlation(Ingrid's stitched matrix)")
    expect.raises(AssertionError, s.fn("validate_correlation"), IMPOSSIBLE.copy(),
                  what="validate_correlation(np.array([[1, 0.9, 0.9], [0.9, 1, -0.5], [0.9, -0.5, 1]]))")


@check(
    "repair_correlation: Ingrid's matrix becomes one Cholesky accepts",
    concept="la.nearest_psd",
    feedback="Clip the eigenvalues at `floor`, rebuild with the same eigenvectors, then divide entry (i, j) by "
    "sqrt(B[i, i] * B[j, j]). The result has ones on its diagonal and a smallest eigenvalue above zero, so "
    "`np.linalg.cholesky` succeeds.",
)
def repairs_ingrid(s):
    C = reference_stitched()
    found = repaired(s, C, "repair_correlation(Ingrid's matrix)")
    expected = reference_repair(C)
    bad = ~np.isclose(found, expected, rtol=1e-9, atol=1e-10)
    if bad.any():
        i, j = (int(k) for k in np.argwhere(bad)[0])
        expect.close(float(found[i, j]), float(expected[i, j]), tol=1e-10, what=f"repair_correlation(Ingrid's matrix)[{i}, {j}]")
    try:
        np.linalg.cholesky(found)
    except np.linalg.LinAlgError:
        raise CheckFailed("`np.linalg.cholesky` still refuses the repaired matrix: it is not positive definite.")


@check(
    "repair_correlation honours floor, and leaves a valid matrix essentially unchanged",
    category="edge",
    concept="la.nearest_psd",
    feedback="Only eigenvalues below `floor` are raised; the others are kept exactly, so a matrix whose eigenvalues "
    "are all above the floor comes back as it went in, to rounding. Pass `floor` through to the clipping rather "
    "than a fixed number.",
)
def floor_and_valid(s):
    found = repaired(s, IMPOSSIBLE.copy(), "repair_correlation(np.array([[1, 0.9, 0.9], [0.9, 1, -0.5], [0.9, -0.5, 1]]), floor=0.05)", floor=0.05)
    expected = reference_repair(IMPOSSIBLE, 0.05)
    expect.true(np.allclose(found, expected, rtol=1e-9, atol=1e-10),
                f"With floor=0.05 the repaired matrix should be {np.round(expected, 6).tolist()}, but it is {np.round(found, 6).tolist()}.")
    valid = reference_common()
    found = repaired(s, valid, "repair_correlation(the common-window matrix)")
    expect.true(np.allclose(found, valid, rtol=0, atol=1e-10),
                f"A valid matrix changed by {np.abs(found - valid).max():.3g}: the repair should leave it alone.")


@check(
    "repair_correlation leaves its argument unchanged",
    category="quality",
    concept="la.nearest_psd",
    feedback="Work on a copy, or on new arrays: Ingrid keeps her original matrix to compare with the repair.",
)
def untouched(s):
    s.expect_no_mutation("repair_correlation", pd.DataFrame(reference_stitched(), index=FUNDS, columns=FUNDS))
    s.expect_no_mutation("repair_correlation", reference_stitched())


def no_rescale(C, floor=1e-6):
    values, V = np.linalg.eigh(np.asarray(C, dtype=float))
    return (V * np.maximum(values, floor)) @ V.T


def no_clip(C, floor=1e-6):
    C = np.asarray(C, dtype=float)
    d = np.sqrt(np.diag(C))
    return C / np.outer(d, d)


@check(
    "Your tests pass on a correct repair",
    category="quality",
    concept="se.unit_tests",
    feedback="Write at least two functions whose names start with `test_`. Each calls `repair_correlation` on a "
    "small matrix you build yourself and asserts something every correct repair must give.",
)
def tests_sound(s):
    outcomes = s.run_tests(replace={"repair_correlation": reference_repair})
    expect.true(len(outcomes) >= 2, f"Ingrid asked for at least two tests; I found {len(outcomes)}.")
    failed = [(name, message) for name, ok, message in outcomes if not ok]
    if failed:
        raise CheckFailed(f"`{failed[0][0]}` fails against a correct repair ({failed[0][1]}). It asserts something "
                          "that is not true of a correct repair.")


@check(
    "Your tests catch a repair that never restores the unit diagonal",
    concept="se.unit_tests",
    feedback="After clipping, the diagonal of the rebuilt matrix is slightly above one, so it is no longer a "
    "correlation matrix. Assert the diagonal of a repaired impossible matrix, within rounding.",
)
def catches_no_rescale(s):
    sound = {name for name, ok, _ in s.run_tests(replace={"repair_correlation": reference_repair}) if ok}
    caught = [name for name, ok, _ in s.run_tests(replace={"repair_correlation": no_rescale}) if name in sound and not ok]
    expect.true(bool(caught), "Your tests all pass against a repair that never restores the unit diagonal.")


@check(
    "Your tests catch a repair that never clips",
    concept="se.unit_tests",
    feedback="Rescaling the diagonal of an impossible matrix changes nothing: its negative eigenvalue survives. "
    "Assert that the repaired matrix has no negative eigenvalue (or that Cholesky accepts it).",
)
def catches_no_clip(s):
    sound = {name for name, ok, _ in s.run_tests(replace={"repair_correlation": reference_repair}) if ok}
    caught = [name for name, ok, _ in s.run_tests(replace={"repair_correlation": no_clip}) if name in sound and not ok]
    expect.true(bool(caught), "Your tests all pass against a repair that never clips the eigenvalues.")
