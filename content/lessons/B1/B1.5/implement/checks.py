import ast
import csv

import numpy as np

from qcheck import CheckFailed, check, expect, short

_CACHE = {}
SLEEVE = ["ABE", "ALD", "ASE", "BMH", "BSA", "BWS", "CFA", "CGP", "CPM", "ELB", "EMW", "FEL", "FLM", "FNM",
          "GRB", "GWC", "HBR", "HLD", "HRL", "IRA", "KMP", "LDR", "LKD", "LWO", "MDO", "MMU", "NGB", "OKG",
          "PNF", "QWL", "RVD", "SBT", "SLH", "SLP", "SRR", "STC", "TRS", "VRC", "WRH", "YRP"]
BANNED = {"eig", "eigh", "eigvals", "eigvalsh", "svd"}
WIDGET = np.array([[2.25, 0.72], [0.72, 0.64]])      # sigma1 1.5, sigma2 0.8, rho 0.6, as in the widget


def sleeve_sigma():
    if "sigma" not in _CACHE:
        with open("prices.csv", encoding="utf-8", newline="") as handle:
            rows = [row for row in csv.DictReader(handle) if row["ticker"] in SLEEVE]
        close = {(row["date"], row["ticker"]): float(row["close"]) for row in rows}
        dates = sorted({row["date"] for row in rows})
        P = np.array([[close[(d, t)] for t in SLEEVE] for d in dates])
        _CACHE["sigma"] = np.cov(P[1:] / P[:-1] - 1, rowvar=False)
    return _CACHE["sigma"].copy()


def pair(s, name, *args, **kwargs):
    result = s.call(name, *args, **kwargs)
    if not (isinstance(result, tuple) and len(result) == 2):
        raise CheckFailed(f"`{name}` should return a pair `(values, vectors)`, but it gave {short(result)}.")
    return result


def expect_eigen_2x2(s, A, what):
    values, vectors = pair(s, "eigen_2x2", A)
    expected = np.linalg.eigvalsh(A)[::-1]
    values = np.asarray(values, dtype=float)
    expect.true(values.shape == (2,), f"`{what}` should give two eigenvalues, but gave {short(values)}.")
    for k in range(2):
        expect.close(float(values[k]), float(expected[k]), kind="numerical", what=f"{what} eigenvalue {k}")
    vectors = np.asarray(vectors, dtype=float)
    expect.true(vectors.shape == (2, 2), f"`{what}` should give a 2 by 2 array of eigenvectors, but gave {short(vectors)}.")
    for k in range(2):
        v = vectors[:, k]
        expect.close(float(np.linalg.norm(v)), 1.0, kind="numerical", what=f"the length of column {k} of the vectors from {what}")
        residual = float(np.abs(A @ v - expected[k] * v).max())
        expect.true(residual <= 1e-9 * max(1.0, float(np.abs(A).max())),
                    f"Column {k} of the vectors from `{what}` is not an eigenvector for the eigenvalue {expected[k]:.6g}: "
                    f"A @ v - lambda * v is off by {residual:.3g}. The columns, not the rows, hold the eigenvectors.")
    expect.close(float(abs(vectors[:, 0] @ vectors[:, 1])), 0.0, kind="numerical", what=f"the dot product of the two eigenvectors from {what}")
    return values, vectors


@check(
    "eigen_2x2: the widget's covariance matrix",
    concept="la.eigen",
    feedback="Solve the characteristic equation with the quadratic formula: lambda = (tr +- sqrt(tr^2 - 4 det)) / 2. "
    "For each eigenvalue, (b, lambda - a) is an eigenvector when b is not zero; divide it by its length. Return "
    "the eigenvectors as the columns of the array, the larger eigenvalue first.",
)
def widget(s):
    expect_eigen_2x2(s, WIDGET, "eigen_2x2(Sigma)")


@check(
    "eigen_2x2: the eigenvalues add up to the trace and multiply to the determinant",
    concept="la.determinant",
    feedback="The characteristic equation lambda^2 - tr lambda + det = 0 says exactly this: the two roots add up to "
    "the trace and multiply to the determinant. If they do not, the formula has a sign or a factor wrong.",
)
def trace_det(s):
    A = np.array([[0.04, 0.012], [0.012, 0.09]])
    values, vectors = expect_eigen_2x2(s, A, "eigen_2x2(two funds)")
    expect.close(float(values[0] + values[1]), 0.13, kind="closed_form", what="the sum of the eigenvalues")
    expect.close(float(values[0] * values[1]), 0.04 * 0.09 - 0.012**2, kind="closed_form", what="the product of the eigenvalues")


@check(
    "eigen_2x2: negative correlation, and a diagonal matrix",
    category="edge",
    concept="la.symmetric_eigen",
    feedback="With b = 0 the vector (b, lambda - a) is zero for one of the eigenvalues, and dividing by its length "
    "fails: when the off-diagonal entry is zero, the axes themselves are the eigenvectors, the axis of the "
    "larger diagonal entry first. A negative covariance needs no special treatment.",
)
def diagonal(s):
    expect_eigen_2x2(s, np.array([[0.04, -0.015], [-0.015, 0.01]]), "eigen_2x2(a negative covariance)")
    expect_eigen_2x2(s, np.array([[0.04, 0.0], [0.0, 0.09]]), "eigen_2x2(np.array([[0.04, 0.0], [0.0, 0.09]]))")


@check(
    "eigen_2x2: a multiple of the identity, where every direction is an eigenvector",
    category="edge",
    concept="la.symmetric_eigen",
    feedback="Two uncorrelated assets with the same variance give a repeated eigenvalue. Every unit vector is "
    "then an eigenvector, and any two at right angles are a correct answer. The discriminant is zero here, and "
    "rounding can make it a hair below zero: never take the square root of a negative number.",
)
def scalar(s):
    expect_eigen_2x2(s, np.array([[0.05, 0.0], [0.0, 0.05]]), "eigen_2x2(0.05 times the identity)")
    expect_eigen_2x2(s, np.array([[0.1 + 0.2, 0.0], [0.0, 0.3]]), "eigen_2x2(a near-multiple of the identity)")


@check(
    "power_iteration: the top eigenpair of the forty-name sleeve",
    concept="la.power_iteration",
    feedback="Repeat v = A v / |A v|. After enough steps v points along the top eigenvector (either sign), and the "
    "Rayleigh quotient of v is the top eigenvalue. Return the eigenvalue first and the unit vector second.",
)
def sleeve(s):
    S = sleeve_sigma()
    value, vector = pair(s, "power_iteration", S, 200, rng=np.random.default_rng(20261201))
    values, vectors = np.linalg.eigh(S)
    expect.close(float(value), float(values[-1]), kind="numerical", what="the eigenvalue from power_iteration(Sigma, 200, rng)")
    vector = np.asarray(vector, dtype=float)
    expect.true(vector.shape == (40,), f"The vector from `power_iteration` should have shape (40,), not {vector.shape}.")
    expect.close(float(np.linalg.norm(vector)), 1.0, kind="numerical", what="the length of the vector from power_iteration")
    expect.close(float(abs(vector @ vectors[:, -1])), 1.0, kind="numerical",
                 what="|v . v1|, the alignment of your vector with the top eigenvector")


@check(
    "power_iteration: reproducible from its generator, and nothing drawn from global state",
    concept="la.power_iteration",
    feedback="Draw the starting vector from the `rng` you are given (`rng.normal(size=n)`), and nothing from "
    "`np.random.normal` or the `random` module. Then the same seed always gives the same answer, and a "
    "different seed a different start.",
)
def reproducible(s):
    s.expect_reproducible("power_iteration", WIDGET, 1)
    expect.true(not s.uses_global_random(within="power_iteration"),
                "`power_iteration` draws from NumPy's global random state; draw from `rng` instead.")


@check(
    "power_iteration takes exactly the number of steps asked for",
    category="edge",
    concept="la.power_iteration",
    feedback="With iterations = 0 the function should return the normalised random start and its Rayleigh "
    "quotient, untouched by A. Loop exactly `iterations` times; do not stop early or add a step of your own.",
)
def zero_steps(s):
    value, vector = pair(s, "power_iteration", WIDGET, 0, rng=np.random.default_rng(7))
    start = np.random.default_rng(7).normal(size=2)
    start = start / np.linalg.norm(start)
    expect.close(float(abs(np.asarray(vector, dtype=float) @ start)), 1.0, kind="numerical",
                 what="the vector after zero steps, compared with the normalised start drawn as rng.normal(size=n)")


@check(
    "rayleigh: the same for a vector and any multiple of it",
    concept="la.quadratic_forms",
    feedback="Divide v' A v by v' v. Without the division the value grows with the square of the vector's length; "
    "with it, an eigenvector gives its eigenvalue and a basis vector e_j gives A[j, j].",
)
def quotient(s):
    S = sleeve_sigma()
    values, vectors = np.linalg.eigh(S)
    expect.close(s.call("rayleigh", S, 3.0 * vectors[:, -1]), float(values[-1]), kind="numerical", what="rayleigh(Sigma, 3 * v1)")
    e = np.zeros(40)
    e[5] = 1.0
    expect.close(s.call("rayleigh", S, e), float(S[5, 5]), kind="closed_form", what="rayleigh(Sigma, e_5)")


@check(
    "Built by hand: no eigen-solver",
    category="quality",
    concept="la.eigen",
    feedback="`np.linalg.eig`, `eigh`, `eigvals`, `eigvalsh` and `svd` are what the checks use to judge your "
    "functions; the point is to compute the same things from the characteristic equation and from repeated "
    "multiplication.",
)
def by_hand(s):
    for name in ("eigen_2x2", "power_iteration", "rayleigh"):
        node = s.function_node(name)
        if node is None:
            raise CheckFailed(f"I could not find a function called `{name}`.")
        found = {n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)} & BANNED
        found |= {n.func.id for n in ast.walk(node) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)} & BANNED
        expect.true(not found, f"`{name}` calls {', '.join(sorted(found))}.")
