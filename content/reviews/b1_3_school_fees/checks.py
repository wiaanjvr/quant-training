import numpy as np

from qcheck import CheckFailed, check, expect, short

GILTS = np.array([[1.03, 0.045, 0.06], [0.0, 1.045, 0.06], [0.0, 0.0, 1.06]])
NEEDS = np.array([180_000.0, 190_000.0, 200_000.0])


def amounts(s, C, needs, what):
    result = s.call("face_amounts", C, needs)
    if not isinstance(result, np.ndarray) or result.shape != (C.shape[1],):
        raise CheckFailed(f"`{what}` should give one face amount per bond, shape {(C.shape[1],)}, but it gave {short(result)}.")
    return result


@check(
    "The Whitcombes' three years, met exactly",
    concept="la.linear_systems",
    feedback="One equation per year: the bonds' payments in that year, weighted by the face amounts, equal the "
    "need. `np.linalg.solve(cash_flows, needs)` solves all three at once.",
)
def whitcombes(s):
    x = amounts(s, GILTS, NEEDS, "face_amounts(cash_flows, needs)")
    expected = np.linalg.solve(GILTS, NEEDS)
    for j in range(3):
        expect.close(float(x[j]), float(expected[j]), kind="money", what=f"face_amounts(cash_flows, needs)[{j}]")
    paid = GILTS @ x
    for t in range(3):
        expect.close(float(paid[t]), float(NEEDS[t]), kind="money", what=f"the payments in year {t + 1}")


@check(
    "Two bonds for two years",
    concept="la.linear_systems",
    feedback="Nothing depends on there being three years: the same solve works for any square system.",
)
def two_years(s):
    C = np.array([[0.05, 1.04], [1.05, 0.0]])
    needs = np.array([50_000.0, 75_000.0])
    x = amounts(s, C, needs, "face_amounts(two bonds, two years)")
    expected = np.linalg.solve(C, needs)
    for j in range(2):
        expect.close(float(x[j]), float(expected[j]), kind="money", what=f"face_amounts(two bonds, two years)[{j}]")


@check(
    "Singular and non-square systems are refused; nothing is inverted",
    category="edge",
    concept="la.conditioning",
    feedback="A note that pays exactly what a mix of the other two bonds pays adds no new column: the matrix is "
    "singular, and its condition number is enormous even when NumPy does not notice and returns nonsense. Three years with two bonds is not square. "
    "Both raise `ValueError`. Use `np.linalg.solve`, not `np.linalg.inv`.",
)
def refused(s):
    three_year = np.array([0.04, 0.04, 1.04])
    two_year = np.array([0.05, 1.05, 0.0])
    note = 0.5 * three_year + two_year            # pays exactly what half a three-year and one two-year gilt pay
    twins = np.column_stack([three_year, two_year, note])
    expect.raises(ValueError, s.fn("face_amounts"), twins, NEEDS.copy(), what="face_amounts(two gilts and a note that replicates them, needs)")
    expect.raises(ValueError, s.fn("face_amounts"), GILTS[:, :2], NEEDS.copy(), what="face_amounts(three years, two bonds)")
    expect.true(not s.uses_call("inv"), "`face_amounts` should solve the system, not invert the matrix.")
