import ast

import numpy as np

from qcheck import CheckFailed, check, expect, short

SHORTCUTS = {"dot", "matmul", "inner", "vdot", "einsum", "tensordot", "outer", "linalg",
             "T", "transpose", "swapaxes", "moveaxis"}
SHEAR = np.array([[1.0, 1.0], [0.0, 1.0]])
SCALE = np.array([[2.0, 0.0], [0.0, 0.5]])
A23 = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
B32 = np.array([[1.0, 0.0], [0.0, -1.0], [2.0, 0.5]])
A34 = np.array([[0.2, -1.0, 0.5, 3.0], [1.5, 0.0, -2.0, 0.25], [0.0, 4.0, 1.0, -0.5]])
B42 = np.array([[1.0, 2.0], [-0.5, 0.0], [3.0, 1.0], [0.25, -4.0]])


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
            found.add("." + n.attr if n.attr == "T" else n.attr)
        elif (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in SHORTCUTS
              and n.func.id not in own):
            found.add(n.func.id)
    return sorted(found)


def expect_matrix(actual, expected, what):
    expected = np.asarray(expected, dtype=float)
    if actual is None:
        raise CheckFailed(f"`{what}` gave None. A function with no `return` statement returns None.")
    if not isinstance(actual, np.ndarray):
        raise CheckFailed(f"`{what}` should give a 2-D NumPy array, but it gave {short(actual)} ({type(actual).__name__}).")
    if actual.shape != expected.shape:
        raise CheckFailed(f"`{what}` has shape {actual.shape}; it should have shape {expected.shape}.")
    for index in np.ndindex(expected.shape):
        expect.close(float(actual[index]), float(expected[index]), kind="closed_form", what=f"{what}{list(index)}")


@check(
    "matmul: rows of the left matrix dotted with columns of the right",
    concept="la.matrix_multiplication",
    feedback="Entry [i, k] of the product is row i of A dotted with column k of B. A (2, 3) matrix times a "
    "(3, 2) matrix gives a (2, 2) result; the shared size, 3, is summed away.",
)
def small_product(s):
    expect_matrix(s.call("matmul", A23, B32), [[7.0, -0.5], [16.0, -2.0]], "matmul(A, B)")


@check(
    "matmul: agrees with NumPy for other shapes",
    concept="la.matmul_shapes",
    feedback="A (3, 4) matrix times a (4, 2) matrix is (3, 2). The result takes its rows from the left matrix "
    "and its columns from the right one.",
)
def other_shapes(s):
    expect_matrix(s.call("matmul", A34, B42), A34 @ B42, "matmul(A34, B42)")
    expect_matrix(s.call("matmul", B42, np.array([[1.0, 0.0, 2.0], [0.5, -1.0, 0.0]])), B42 @ np.array([[1.0, 0.0, 2.0], [0.5, -1.0, 0.0]]),
                  "matmul(B42, C23)")


@check(
    "matmul: the order of the factors matters",
    concept="la.matrix_multiplication",
    feedback="Shearing and then scaling is a different map from scaling and then shearing. If both orders "
    "give you the same answer, your loops are not taking rows from the left matrix and columns from the right.",
)
def order(s):
    expect_matrix(s.call("matmul", SHEAR, SCALE), SHEAR @ SCALE, "matmul(shear, scale)")
    expect_matrix(s.call("matmul", SCALE, SHEAR), SCALE @ SHEAR, "matmul(scale, shear)")


@check(
    "matmul refuses shapes whose inner sizes differ",
    category="edge",
    concept="la.matmul_shapes",
    feedback="A (2, 3) matrix can multiply a matrix with 3 rows, nothing else. Compare A's number of columns "
    "with B's number of rows before looping, and raise `ValueError` when they differ; otherwise the loops "
    "silently use part of a row, or run off the end.",
)
def mismatch(s):
    fn = s.fn("matmul")
    expect.raises(ValueError, fn, A23, A23, what="matmul(A with shape (2, 3), A with shape (2, 3))")
    expect.raises(ValueError, fn, A23, np.ones((4, 2)), what="matmul(A with shape (2, 3), B with shape (4, 2))")


@check(
    "matmul: a row times a column, and a column times a row",
    category="edge",
    concept="la.matmul_shapes",
    feedback="A (1, n) row times an (n, 1) column is a (1, 1) matrix holding their dot product. The other "
    "order, (n, 1) times (1, n), is an (n, n) matrix of every product of pairs. Both are ordinary products "
    "and the result stays 2-D.",
)
def thin(s):
    row = np.array([[0.5, 0.3, 0.2]])
    column = np.array([[0.02], [-0.01], [0.03]])
    expect_matrix(s.call("matmul", row, column), [[0.013]], "matmul(row, column)")
    expect_matrix(s.call("matmul", column, row), column @ row, "matmul(column, row)")


@check(
    "transpose: rows become columns",
    concept="la.transpose",
    feedback="An (m, n) matrix becomes (n, m), with result[j, i] equal to A[i, j]. Transposing twice gives "
    "back the matrix you started with.",
)
def transposed(s):
    expect_matrix(s.call("transpose", A23), A23.transpose(), "transpose(A)")
    once = s.call("transpose", A34)
    expect_matrix(s.call("transpose", once), A34, "transpose(transpose(A34))")


@check(
    "The transpose of a product is the product of the transposes, in reverse order",
    category="numerical",
    concept="la.transpose",
    feedback="(AB) transposed equals B transposed times A transposed. If this fails while the other checks "
    "pass, the order in one of your functions is reversed.",
)
def reverse_order(s):
    left = s.call("transpose", s.call("matmul", A34, B42))
    right = s.call("matmul", s.call("transpose", B42), s.call("transpose", A34))
    expect_matrix(left, (A34 @ B42).transpose(), "transpose(matmul(A34, B42))")
    expect_matrix(right, (A34 @ B42).transpose(), "matmul(transpose(B42), transpose(A34))")


@check(
    "is_symmetric: a tolerance for float noise, and False for anything not square",
    category="edge",
    concept="la.transpose",
    feedback="Symmetric means square and equal to its own transpose. Computed matrices can differ from exact "
    "symmetry in the last binary digits, so compare within 1e-12 rather than with `==`. A matrix that is "
    "not square cannot equal its transpose, whose shape is different: return False, not an error.",
)
def symmetric(s):
    covariance = np.array([[0.04, 0.012, -0.006], [0.012, 0.09, 0.0], [-0.006, 0.0, 0.0025]])
    expect.equal(s.call("is_symmetric", covariance), True, what="is_symmetric(covariance)")
    noisy = covariance.copy()
    noisy[0, 1] += 1e-16
    expect.equal(s.call("is_symmetric", noisy), True, what="is_symmetric(covariance with 1e-16 of float noise)")
    lopsided = covariance.copy()
    lopsided[2, 0] = 0.006
    expect.equal(s.call("is_symmetric", lopsided), False, what="is_symmetric(a matrix with one entry's sign flipped)")
    expect.equal(s.call("is_symmetric", A23), False, what="is_symmetric(a (2, 3) matrix)")


@check(
    "gram: every pair of rows dotted together, a symmetric matrix",
    concept="la.vectors",
    feedback="W W-transpose is (m, n) times (n, m), so it is (m, m): one entry for every pair of rows. "
    "Entry [i, i] is row i's squared length, and entry [i, k] equals entry [k, i].",
)
def overlap(s):
    W = np.array([[0.5, 0.5, 0.0, 0.0], [0.25, 0.25, 0.25, 0.25], [0.0, 0.0, 0.4, 0.6]])
    expect_matrix(s.call("gram", W), W @ W.transpose(), "gram(W)")


@check(
    "Built by hand: no ready-made products or transposes",
    category="quality",
    concept="la.matrix_multiplication",
    feedback="The point is to see the loops that `@` and `.T` hide. Use loops, or element-wise `*` with "
    "`.sum()`, and leave `@`, `np.dot`, `np.matmul`, `np.einsum`, `.T`, `np.transpose` and `np.linalg` for "
    "the lessons that follow.",
)
def by_hand(s):
    for name in ("matmul", "transpose", "is_symmetric", "gram"):
        used = shortcuts_in(s, name)
        expect.true(not used, f"`{name}` uses NumPy's ready-made {', '.join('`' + u + '`' for u in used)}. Build it from loops instead.")
