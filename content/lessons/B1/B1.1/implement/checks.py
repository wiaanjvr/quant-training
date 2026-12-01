import ast
import csv

import numpy as np

from qcheck import CheckFailed, check, expect, short

_CACHE = {}
SHORTCUTS = {"dot", "matmul", "inner", "vdot", "einsum", "tensordot", "outer", "norm", "linalg"}


def book():
    """Tickers, the weights matrix (accounts x tickers) and the last day's returns, read with csv only."""
    if "book" not in _CACHE:
        with open("prices.csv", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        tickers = sorted({row["ticker"] for row in rows})
        dates = sorted({row["date"] for row in rows})
        close = {(row["date"], row["ticker"]): float(row["close"]) for row in rows}
        r = np.array([close[(dates[-1], t)] / close[(dates[-2], t)] - 1 for t in tickers])
        with open("holdings.csv", encoding="utf-8", newline="") as handle:
            held = list(csv.DictReader(handle))
        accounts = sorted({row["account_id"] for row in held})
        values = np.zeros((len(accounts), len(tickers)))
        for row in held:
            values[accounts.index(row["account_id"]), tickers.index(row["ticker"])] = float(row["market_value"])
        _CACHE["book"] = (tickers, values / values.sum(axis=1, keepdims=True), r, held, close, dates)
    return _CACHE["book"]


def shortcuts_in(s, name):
    """NumPy's ready-made products used inside the named function."""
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


def expect_vector(actual, expected, what, kind="closed_form"):
    expected = np.asarray(expected, dtype=float)
    if actual is None:
        raise CheckFailed(f"`{what}` gave None. A function with no `return` statement returns None.")
    if not isinstance(actual, np.ndarray):
        raise CheckFailed(f"`{what}` should give a 1-D NumPy array, but it gave {short(actual)} ({type(actual).__name__}).")
    if actual.shape != expected.shape:
        raise CheckFailed(f"`{what}` has shape {actual.shape}; it should have shape {expected.shape}.")
    for i, (a, e) in enumerate(zip(actual.astype(float), expected)):
        expect.close(a, float(e), kind=kind, what=f"{what}[{i}]")


@check(
    "dot: weights against a day's returns give the portfolio's return",
    concept="la.vectors",
    feedback="The dot product multiplies matching entries and adds the products: "
    "0.5 x 0.02 + 0.3 x (-0.01) + 0.2 x 0.03.",
)
def dot_small(s):
    value = s.call("dot", np.array([0.5, 0.3, 0.2]), np.array([0.02, -0.01, 0.03]))
    expect.close(value, 0.013, kind="closed_form", what="dot(np.array([0.5, 0.3, 0.2]), np.array([0.02, -0.01, 0.03]))")
    value = s.call("dot", [2.0, -1.0], [3.0, 4.0])
    expect.close(value, 2.0, kind="closed_form", what="dot([2.0, -1.0], [3.0, 4.0])")


@check(
    "dot: quantities against prices value an account to the cent",
    concept="la.vectors",
    feedback="Holdings times prices is a dot product: each quantity times its own price, added up. The "
    "custodian's market values for the account should agree with it to the cent.",
)
def dot_values_account(s):
    tickers, W, r, held, close, dates = book()
    rows = [row for row in held if row["account_id"] == "ACC0026"]
    q = np.array([float(row["quantity"]) for row in rows])
    p = np.array([close[(dates[-1], row["ticker"])] for row in rows])
    custodian = sum(float(row["market_value"]) for row in rows)
    expect.close(s.call("dot", q, p), custodian, kind="money", what="dot(q, p) for ACC0026")


@check(
    "dot refuses vectors of different lengths",
    category="edge",
    concept="la.vectors",
    feedback="Entry j of one vector must meet entry j of the other. When the lengths differ, some entry has "
    "no partner: compare `len(a)` with `len(b)` first and raise `ValueError`. Python's `zip` would quietly "
    "drop the extra entries and give a wrong number.",
)
def dot_lengths(s):
    fn = s.fn("dot")
    expect.raises(ValueError, fn, np.array([0.5, 0.5]), np.array([0.01, 0.02, 0.03]),
                  what="dot(np.array([0.5, 0.5]), np.array([0.01, 0.02, 0.03]))")


@check(
    "norm: the Euclidean length",
    concept="la.vectors",
    feedback="The Euclidean length is the square root of the sum of squared entries, which is the square "
    "root of the vector's dot product with itself. Negative entries count, squared.",
)
def norm_values(s):
    expect.close(s.call("norm", np.array([3.0, -4.0])), 5.0, kind="closed_form", what="norm(np.array([3.0, -4.0]))")
    w = np.array([0.4, 0.2, 0.2, 0.1, 0.1])
    expect.close(s.call("norm", w), float(np.linalg.norm(w)), kind="closed_form", what="norm(np.array([0.4, 0.2, 0.2, 0.1, 0.1]))")


@check(
    "matvec: one dot product per row",
    concept="la.matrices",
    feedback="Entry i of the result is row i of the matrix dotted with the vector, so a `(2, 3)` matrix and a "
    "length-3 vector give a 1-D array of length 2. Summing down the columns instead gives one number per "
    "column, which is a different product.",
)
def matvec_small(s):
    M = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
    expect_vector(s.call("matvec", M, np.array([1.0, 0.0, -1.0])), [-2.0, -2.0], "matvec(M, np.array([1.0, 0.0, -1.0]))")
    expect_vector(s.call("matvec", M, np.array([0.5, 0.5, 0.0])), [1.5, 4.5], "matvec(M, np.array([0.5, 0.5, 0.0]))")


@check(
    "matvec: every account's return on the last day, as W @ r gives it",
    concept="la.matrices",
    feedback="With W of shape (72, 60) and r of shape (60,), the result has one return per account: shape (72,).",
)
def matvec_book(s):
    tickers, W, r, held, close, dates = book()
    expect_vector(s.call("matvec", W, r), W @ r, "matvec(W, r)")


@check(
    "matvec refuses a vector that does not match the columns",
    category="edge",
    concept="la.matrices",
    feedback="A `(m, n)` matrix can only multiply a vector of length n: every column needs an entry to scale "
    "it. Compare `M.shape[1]` with the vector's length and raise `ValueError` when they differ.",
)
def matvec_shapes(s):
    fn = s.fn("matvec")
    M = np.ones((3, 4))
    expect.raises(ValueError, fn, M, np.ones(3), what="matvec(np.ones((3, 4)), np.ones(3))")
    expect.raises(ValueError, fn, M, np.ones(5), what="matvec(np.ones((3, 4)), np.ones(5))")


@check(
    "combine: each vector scaled by its coefficient, then added",
    concept="la.linear_combinations",
    feedback="A linear combination multiplies each vector (a row of `vectors`) by its own coefficient and adds "
    "the results entry by entry. The answer is one vector, as long as each of the inputs.",
)
def combine_models(s):
    models = np.array([[0.6, 0.4, 0.0], [0.0, 0.5, 0.5]])
    expect_vector(s.call("combine", models, np.array([0.5, 0.5])), [0.3, 0.45, 0.25], "combine(models, np.array([0.5, 0.5]))")
    vectors = np.array([[1.0, 2.0, 0.0, -1.0], [0.5, 0.0, 3.0, 1.0], [2.0, -1.0, 1.0, 0.0]])
    c = np.array([0.2, -1.5, 0.75])
    expect_vector(s.call("combine", vectors, c), c @ vectors, "combine(vectors, np.array([0.2, -1.5, 0.75]))")


@check(
    "Edges: single entries, a single row and mismatched counts",
    category="edge",
    concept="la.linear_combinations",
    feedback="The same definitions hold at the smallest sizes: a dot product of one-entry vectors, a matrix "
    "with one row, a combination of one vector. And a combination needs exactly one coefficient per vector.",
)
def small_sizes(s):
    expect.close(s.call("dot", np.array([0.25]), np.array([0.04])), 0.01, kind="closed_form", what="dot(np.array([0.25]), np.array([0.04]))")
    expect_vector(s.call("matvec", np.array([[0.2, 0.3, 0.5]]), np.array([0.01, 0.02, -0.01])), [0.003],
                  "matvec(np.array([[0.2, 0.3, 0.5]]), np.array([0.01, 0.02, -0.01]))")
    expect_vector(s.call("combine", np.array([[0.1, 0.9]]), np.array([1.0])), [0.1, 0.9], "combine(np.array([[0.1, 0.9]]), np.array([1.0]))")
    expect.raises(ValueError, s.fn("combine"), np.ones((2, 3)), np.ones(3), what="combine(np.ones((2, 3)), np.ones(3))")


@check(
    "Built by hand: no ready-made products",
    category="quality",
    concept="la.vectors",
    feedback="The point of this exercise is to see the sums of products that `@` hides. Write the four with "
    "loops, or with element-wise `*` and `.sum()`, and leave `@`, `np.dot`, `np.matmul`, `np.inner`, "
    "`np.einsum` and `np.linalg` for later lessons.",
)
def by_hand(s):
    for name in ("dot", "norm", "matvec", "combine"):
        used = shortcuts_in(s, name)
        expect.true(not used, f"`{name}` uses NumPy's ready-made {', '.join('`' + u + '`' for u in used)}. Build it from sums of products instead.")
