import ast

import numpy as np

from qcheck import CheckFailed, check, expect, short

FUNDS = np.array([[0.25, 0.55, 0.97], [0.55, 0.40, 0.00], [0.20, 0.05, 0.03]])
TARGET = np.array([0.60, 0.30, 0.10])
SHORTCUTS = {"linalg", "dot", "matmul", "inner", "einsum", "solve", "inv", "det"}


def shortcuts_in(s, name):
    node = s.function_node(name)
    if node is None:
        raise CheckFailed(f"I could not find a function called `{name}`. Define it with `def` at the top level.")
    own = {n.name for n in ast.walk(s.tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    found = set()
    for n in ast.walk(node):
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.MatMult):
            found.add("@")
        elif isinstance(n, ast.Attribute) and n.attr in SHORTCUTS:
            found.add(n.attr)
        elif (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in SHORTCUTS
              and n.func.id not in own):
            found.add(n.func.id)
    return sorted(found)


def expect_array(actual, expected, what, kind="closed_form"):
    expected = np.asarray(expected, dtype=float)
    if actual is None:
        raise CheckFailed(f"`{what}` gave None. A function with no `return` statement returns None.")
    if not isinstance(actual, np.ndarray):
        raise CheckFailed(f"`{what}` should give a NumPy array, but it gave {short(actual)} ({type(actual).__name__}).")
    if actual.shape != expected.shape:
        raise CheckFailed(f"`{what}` has shape {actual.shape}; it should have shape {expected.shape}.")
    for index in np.ndindex(expected.shape):
        expect.close(float(actual[index]), float(expected[index]), kind=kind, what=f"{what}{list(index)}")


@check(
    "det3: the fund matrix and two others, as NumPy computes them",
    concept="la.determinant",
    feedback="Expand along the first row: each entry of row 1 times the determinant of the 2 by 2 matrix left "
    "when its row and column are deleted, with signs +, -, +. The middle term's minus sign is the usual slip.",
)
def determinants(s):
    expect.close(s.call("det3", FUNDS), float(np.linalg.det(FUNDS)), kind="numerical", what="det3(funds)")
    M = np.array([[2.0, -1.0, 0.5], [1.0, 3.0, -2.0], [0.0, 4.0, 1.0]])
    expect.close(s.call("det3", M), float(np.linalg.det(M)), kind="numerical", what="det3(M)")
    flipped = np.array([[0.0, 1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
    expect.close(s.call("det3", flipped), -1.0, kind="closed_form", what="det3(a matrix that swaps two axes)")


@check(
    "det3: two identical columns give zero",
    category="edge",
    concept="la.determinant",
    feedback="A matrix with two identical columns squashes space flat, so its determinant is zero. Built from "
    "the cofactor formula with these exact entries, the terms cancel exactly.",
)
def identical_columns(s):
    copies = np.array([[0.25, 0.5, 0.5], [0.5, 0.25, 0.25], [0.25, 0.25, 0.25]])
    expect.close(s.call("det3", copies), 0.0, tol=1e-15, what="det3(a matrix whose last two columns are identical)")


@check(
    "solve_by_elimination: Naledi's fund mix",
    concept="la.linear_systems",
    feedback="Eliminate below each pivot, then back-substitute from the last row up. The weights should "
    "reproduce the target exactly when multiplied out: A w = b.",
)
def fund_mix(s):
    w = s.call("solve_by_elimination", FUNDS, TARGET)
    expect_array(w, np.linalg.solve(FUNDS, TARGET), "solve_by_elimination(A, target)", kind="numerical")


@check(
    "solve_by_elimination: a larger system",
    concept="la.linear_systems",
    feedback="Nothing in the method is specific to three unknowns: loop over every column for elimination and "
    "every row for back substitution, using the matrix's size.",
)
def larger(s):
    M = np.array([
        [4.0, -1.0, 0.0, 2.0, 1.0],
        [1.0, 5.0, -2.0, 0.0, 0.5],
        [0.0, 2.0, 6.0, -1.0, 1.0],
        [2.0, 0.0, 1.0, 7.0, -3.0],
        [1.0, 1.0, 0.0, -2.0, 8.0],
    ])
    y = np.array([1.0, -2.0, 0.5, 3.0, 4.0])
    expect_array(s.call("solve_by_elimination", M, y), np.linalg.solve(M, y), "solve_by_elimination(M, y)", kind="numerical")


@check(
    "solve_by_elimination: a zero first pivot needs a row swap",
    category="edge",
    concept="la.linear_systems",
    feedback="The first entry of the first row is zero, but the system has a unique answer. Partial pivoting "
    "swaps in the row with the largest entry in the column before eliminating; without it the method divides "
    "by zero.",
)
def zero_pivot(s):
    M = np.array([[0.0, 2.0, 1.0], [1.0, 1.0, 1.0], [2.0, 1.0, 3.0]])
    y = np.array([3.0, 6.0, 13.0])
    expect_array(s.call("solve_by_elimination", M, y), np.linalg.solve(M, y), "solve_by_elimination(M, y)", kind="numerical")


@check(
    "solve_by_elimination: tiny pivots are swapped away, not divided by",
    category="numerical",
    concept="py.float_precision",
    feedback="A pivot of 1e-17 is not zero, so the system can be solved, but dividing by it creates numbers of "
    "size 1e17 that swamp everything else in floating point. Partial pivoting chooses the largest entry "
    "in the column, which keeps the multipliers at most 1 in size.",
)
def tiny_pivot(s):
    M = np.array([[1e-17, 1.0], [1.0, 1.0]])
    y = np.array([1.0, 2.0])
    expect_array(s.call("solve_by_elimination", M, y), np.linalg.solve(M, y), "solve_by_elimination(M, y)", kind="numerical")


@check(
    "solve_by_elimination refuses a singular system and changes nothing it was given",
    category="edge",
    concept="la.inverse",
    feedback="When no usable pivot remains in a column (below 1e-12 after pivoting), the columns are dependent "
    "and there is no unique answer: raise `ValueError`. Eliminate on copies, `np.array(A, dtype=float)`, so the "
    "caller's matrix and target are untouched.",
)
def singular(s):
    copies = np.array([[0.25, 0.55, 0.55], [0.55, 0.40, 0.40], [0.20, 0.05, 0.05]])
    expect.raises(ValueError, s.fn("solve_by_elimination"), copies, TARGET.copy(),
                  what="solve_by_elimination(a matrix with two identical columns, target)")
    s.expect_no_mutation("solve_by_elimination", FUNDS.copy(), TARGET.copy())


@check(
    "inverse2: the formula, and A times its inverse is the identity",
    concept="la.matrix_multiplication",
    feedback="Swap the diagonal entries, negate the off-diagonal ones, and divide everything by ad - bc. "
    "Multiplying the result by the original matrix should give the identity.",
)
def inverse(s):
    M = np.array([[0.04, 0.012], [0.012, 0.09]])
    found = s.call("inverse2", M)
    expect_array(found, np.linalg.inv(M), "inverse2(M)", kind="numerical")
    expect_array(found @ M, np.eye(2), "inverse2(M) @ M", kind="numerical")


@check(
    "inverse2 refuses two perfect copies",
    category="edge",
    concept="la.determinant",
    feedback="Two assets that are perfect copies, each with variance 0.04, have covariance [[0.04, 0.04], "
    "[0.04, 0.04]]: ad - bc is zero and there is no inverse. Raise `ValueError` rather than dividing by zero.",
)
def copies(s):
    expect.raises(ValueError, s.fn("inverse2"), np.array([[0.04, 0.04], [0.04, 0.04]]),
                  what="inverse2(np.array([[0.04, 0.04], [0.04, 0.04]]))")


@check(
    "Built by hand: nothing from np.linalg",
    category="quality",
    concept="la.linear_systems",
    feedback="The point is to see the elimination and the cofactors that `np.linalg` hides. Use loops and "
    "arithmetic; the checks compare your results with NumPy's.",
)
def by_hand(s):
    for name in ("det3", "solve_by_elimination", "inverse2"):
        used = shortcuts_in(s, name)
        expect.true(not used, f"`{name}` uses NumPy's ready-made {', '.join('`' + u + '`' for u in used)}. Build it by hand instead.")
