# Ingrid's stress matrix: stitched_correlation, common_window_correlation, validate_correlation,
# repair_correlation, and at least two test_ functions for the repair.
import numpy as np
import pandas as pd


def stitched_correlation(history):
    """Each pair over the days both funds have a return: pandas skips missing values pair by pair."""
    return history.corr()


def common_window_correlation(history):
    """Every pair over the same days: those on which every fund has a return."""
    return history.dropna().corr()


def validate_correlation(C, tol=1e-10):
    """Assert that C is a possible correlation matrix; return None when it is."""
    C = np.asarray(C, dtype=float)
    assert C.ndim == 2 and C.shape[0] == C.shape[1], f"not square: shape {C.shape}"
    assert np.allclose(C, C.T), "not symmetric"
    assert np.allclose(np.diag(C), 1.0), f"diagonal is not all ones: {np.diag(C)}"
    assert np.all(np.abs(C) <= 1.0 + tol), f"an entry lies outside [-1, 1]: {np.abs(C).max():.6g}"
    smallest = np.linalg.eigvalsh(C)[0]
    assert smallest >= -tol, f"not positive semi-definite: smallest eigenvalue {smallest:.6g}"


def repair_correlation(C, floor=1e-6):
    """Clip the eigenvalues at floor, rebuild, and rescale to a unit diagonal."""
    values, V = np.linalg.eigh(np.asarray(C, dtype=float))
    B = V @ np.diag(np.maximum(values, floor)) @ V.T
    scale = np.sqrt(np.diag(B))
    return B / np.outer(scale, scale)


IMPOSSIBLE = np.array([[1.0, 0.9, 0.9], [0.9, 1.0, -0.5], [0.9, -0.5, 1.0]])


def test_repair_has_unit_diagonal():
    repaired = repair_correlation(IMPOSSIBLE)
    np.testing.assert_allclose(np.diag(repaired), 1.0)


def test_repair_has_no_negative_eigenvalue():
    repaired = repair_correlation(IMPOSSIBLE)
    assert np.linalg.eigvalsh(repaired)[0] > 0


def test_repair_leaves_a_valid_matrix_alone():
    valid = np.array([[1.0, 0.3], [0.3, 1.0]])
    np.testing.assert_allclose(repair_correlation(valid), valid, atol=1e-12)


history = pd.read_csv("stress_history.csv", index_col="date")
stress_vols = np.array([0.28, 0.28, 0.30, 0.07, 0.20])       # MWEI, MWEF, HAEF, SGBE, KGLD: a year, as decimals
active = np.array([-0.40, 0.40, 0.00, 0.05, -0.05])           # the Whitlock trust minus the flagship

stitched = stitched_correlation(history)
common = common_window_correlation(history)
repaired = repair_correlation(stitched)
for label, C in [("stitched", stitched), ("common window", common), ("repaired", repaired)]:
    variance = active @ (np.asarray(C) * np.outer(stress_vols, stress_vols)) @ active
    print(f"{label:>14}: tracking variance {variance:.6f}, tracking error",
          round(float(np.sqrt(variance)), 4) if variance >= 0 else "undefined")
try:
    validate_correlation(stitched)
except AssertionError as problem:
    print("Ingrid's matrix fails:", problem)
