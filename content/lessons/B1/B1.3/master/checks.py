import csv

import numpy as np

from qcheck import CheckFailed, check, expect, short

TARGET = np.array([0.60, 0.30, 0.10])
KEYS = {"status", "weights", "condition", "sensitivity"}


def columns(*funds):
    with open("factsheets.csv", encoding="utf-8", newline="") as handle:
        table = {row["fund_id"]: [float(row["equity"]), float(row["bonds"]), float(row["cash"])] for row in csv.DictReader(handle)}
    return np.array([table[f] for f in funds]).transpose()


def reference_sensitivity(A, b, unit=0.001):
    """Nine fresh solves, each from the original matrix with one entry nudged."""
    w = np.linalg.solve(A, b)
    largest = 0.0
    for i in range(A.shape[0]):
        for j in range(A.shape[1]):
            nudged = A.copy()
            nudged[i, j] += unit
            largest = max(largest, float(np.abs(np.linalg.solve(nudged, b) - w).max()))
    return largest


def expect_array(actual, expected, what, kind="numerical"):
    expected = np.asarray(expected, dtype=float)
    if actual is None:
        raise CheckFailed(f"`{what}` gave None.")
    if not isinstance(actual, np.ndarray):
        raise CheckFailed(f"`{what}` should be a NumPy array, but it is {short(actual)} ({type(actual).__name__}).")
    if actual.shape != expected.shape:
        raise CheckFailed(f"`{what}` has shape {actual.shape}; it should have shape {expected.shape}.")
    for index in np.ndindex(expected.shape):
        expect.close(float(actual[index]), float(expected[index]), kind=kind, what=f"{what}{list(index)}")


def assessed(s, A, label):
    result = s.call("assess", A, TARGET.copy())
    if not isinstance(result, dict):
        raise CheckFailed(f"`assess({label}, target)` should return a dictionary, but it gave {short(result)}.")
    if set(result) != KEYS:
        raise CheckFailed(f"`assess({label}, target)` should have exactly the keys {sorted(KEYS)}, but it has {sorted(result)}.")
    return result


def expect_assessment(s, funds, status, scale=1.0):
    A = scale * columns(*funds)
    label = ", ".join(funds) + (" in per cent" if scale != 1.0 else "")
    result = s.call("assess", A, scale * TARGET)
    if not isinstance(result, dict) or set(result) != KEYS:
        result = assessed(s, A, label)
    expect.equal(result["status"], status, what=f"assess({label}, target)['status']")
    if status == "singular":
        expect.true(result["weights"] is None and result["sensitivity"] is None,
                    f"For a singular trio, `assess({label}, target)` should give None for the weights and the sensitivity.")
        return result
    expect_array(result["weights"], np.linalg.solve(A, scale * TARGET), f"assess({label}, target)['weights']")
    expect.close(result["condition"], float(np.linalg.cond(A)), kind="numerical", what=f"assess({label}, target)['condition']")
    expect.close(result["sensitivity"], reference_sensitivity(A, scale * TARGET), kind="numerical", what=f"assess({label}, target)['sensitivity']")
    return result


@check(
    "solve_mix: a well-conditioned trio reproduces the target",
    concept="la.linear_systems",
    feedback="Solve A w = b directly with `np.linalg.solve`; the weights should multiply back out to the target.",
)
def solves(s):
    A = columns("KCF", "OBA", "FGE")
    w = s.call("solve_mix", A, TARGET.copy())
    expect_array(w, [22 / 57, 25 / 114, 45 / 114], "solve_mix(KCF, OBA, FGE, target)")
    expect.true(not s.uses_call("inv"), "Solve the system; do not invert the matrix (`np.linalg.inv`).")


@check(
    "solve_mix refuses identical share classes and non-square matrices",
    category="edge",
    concept="la.inverse",
    feedback="A matrix with dependent columns has no inverse and no unique mix, but rounding hides it: test the "
    "condition number against 1e12 and turn NumPy's `LinAlgError` into a `ValueError`. A matrix with more funds "
    "than asset classes is not square and has no unique answer either.",
)
def refuses(s):
    fn = s.fn("solve_mix")
    expect.raises(ValueError, fn, columns("KCF", "OBA", "OBI"), TARGET.copy(), what="solve_mix(KCF, OBA, OBI, target)")
    expect.raises(ValueError, fn, columns("OBI", "OBA", "KCF"), TARGET.copy(), what="solve_mix(OBI, OBA, KCF, target)")
    expect.raises(ValueError, fn, columns("WSB", "FGE", "SMM", "TGF"), TARGET.copy(), what="solve_mix(four funds, target)")


@check(
    "rounding_sensitivity: nine nudges, each from the original matrix",
    concept="la.conditioning",
    feedback="For every entry of A in turn, copy the original A, add `unit` to that one entry, solve again, and "
    "record the largest absolute change in any weight. Nudging the same matrix cumulatively, or nudging the "
    "target instead of A, measures something else.",
)
def sensitivity(s):
    for funds in (("KCF", "OBA", "FGE"), ("KCF", "OBA", "RBF")):
        A = columns(*funds)
        expect.close(s.call("rounding_sensitivity", A, TARGET.copy()), reference_sensitivity(A, TARGET), kind="numerical",
                     what=f"rounding_sensitivity({', '.join(funds)}, target)")


@check(
    "rounding_sensitivity leaves the matrix unchanged",
    category="quality",
    concept="py.float_precision",
    feedback="Nudge a copy, `A.copy()`, not the matrix you were given: the caller goes on to use it, and a "
    "matrix that has drifted by 0.001 in nine places is a different set of funds.",
)
def untouched(s):
    s.expect_no_mutation("rounding_sensitivity", columns("KCF", "OBA", "FGE"), TARGET.copy())


@check(
    "assess: a usable trio",
    concept="la.conditioning",
    feedback="A trio is ok when it is not singular, its condition number is at most 100, and no weight is below "
    "-1e-9. The dictionary carries the weights, `np.linalg.cond(A)` and the rounding sensitivity.",
)
def usable(s):
    expect_assessment(s, ("KCF", "OBA", "FGE"), "ok")
    expect_assessment(s, ("WSB", "FGE", "SMM"), "ok")


@check(
    "assess: a short position, a fragile trio and a singular one",
    concept="la.linear_systems",
    feedback="Apply the statuses in order: singular when `solve_mix` refuses (weights and sensitivity None), "
    "fragile when the condition number is above 100, short when a weight is below -1e-9, ok otherwise.",
)
def verdicts(s):
    expect_assessment(s, ("KCF", "OBA", "WSB"), "short")
    expect_assessment(s, ("KCF", "OBA", "RBF"), "fragile")
    expect_assessment(s, ("KCF", "OBA", "OBI"), "singular")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.conditioning",
    feedback="A hidden case is a trio of three quite different funds that is nearly dependent, and another that "
    "is both badly conditioned and short. Conditioning comes from dependence among the columns, which a glance "
    "at the fund names cannot reveal, and fragile is decided before short.",
)
def nearly_dependent(s):
    expect_assessment(s, ("TGF", "WSB", "FGE"), "fragile")
    expect_assessment(s, ("OBA", "RBF", "TGF"), "fragile")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.inverse",
    feedback="A hidden case uses a fund that is an exact blend of two others, so no two columns are equal but "
    "the matrix is still singular; another passes a matrix with more funds than asset classes. The first is "
    "singular; the second cannot be assessed at all and raises `ValueError`.",
)
def blend_and_shape(s):
    A = columns("WSB", "FGE", "WSB")
    A[:, 2] = 0.25 * A[:, 0] + 0.75 * A[:, 1]
    result = assessed(s, A, "a blended trio")
    expect.equal(result["status"], "singular", what="assess(...)['status']")
    expect.raises(ValueError, s.fn("assess"), columns("WSB", "FGE", "SMM", "TGF"), TARGET.copy(), what="assess(four funds, target)")


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="la.determinant",
    feedback="A hidden case gives the same trios with the factsheets and the target in per cent (60 rather than "
    "0.60). The weights and every verdict must be unchanged, because the problem is the same. A rule based on "
    "the size of the determinant changes its mind when the units change; the condition number does not.",
)
def per_cent(s):
    expect_assessment(s, ("KCF", "OBA", "FGE"), "ok", scale=100.0)
    expect_assessment(s, ("KCF", "OBA", "RBF"), "fragile", scale=100.0)
    expect_assessment(s, ("KCF", "OBA", "WSB"), "short", scale=100.0)
    expect_assessment(s, ("KCF", "OBA", "OBI"), "singular", scale=100.0)
