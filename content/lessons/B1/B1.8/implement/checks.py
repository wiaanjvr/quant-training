import ast
import csv

import numpy as np
import scipy.linalg

from qcheck import CheckFailed, check, expect, short

_CACHE = {}


def centred_products():
    """Centred daily NAV returns of MWEI, MWEF, SGBE, KGLD and CPIT (782, 5), read with csv only."""
    if "F" not in _CACHE:
        funds = ["MWEI", "MWEF", "SGBE", "KGLD", "CPIT"]
        with open("fund_prices.csv", encoding="utf-8", newline="") as handle:
            nav = {(row["date"], row["fund_id"]): float(row["nav"]) for row in csv.DictReader(handle) if row["fund_id"] in funds}
        dates = sorted({d for d, _ in nav})
        P = np.array([[nav[(d, f)] for f in funds] for d in dates])
        F = P[1:] / P[:-1] - 1
        _CACHE["F"] = F - F.mean(axis=0)
    return _CACHE["F"].copy()


def triple(s, X, what):
    result = s.call("svd_from_eigh", X)
    if not (isinstance(result, tuple) and len(result) == 3):
        raise CheckFailed(f"`{what}` should return `(U, s, Vt)`, but gave {short(result)}.")
    U, sv, Vt = (np.asarray(x, dtype=float) for x in result)
    T, k = X.shape
    if U.shape != (T, k) or sv.shape != (k,) or Vt.shape != (k, k):
        raise CheckFailed(f"`{what}` gave shapes {U.shape}, {sv.shape} and {Vt.shape}; they should be {(T, k)}, {(k,)} and {(k, k)}.")
    return U, sv, Vt


def expect_svd(s, X, what):
    U, sv, Vt = triple(s, X, what)
    U0, s0, Vt0 = np.linalg.svd(X, full_matrices=False)
    for i in range(len(s0)):
        expect.close(float(sv[i]), float(s0[i]), rel=1e-8, what=f"singular value {i} from {what}")
    for i in range(len(s0)):
        a, b = float(U[:, i] @ U0[:, i]), float(Vt[i] @ Vt0[i])
        expect.true(abs(abs(b) - 1) < 1e-6, f"Row {i} of Vt from `{what}` is not the right singular vector v_{i} (|v . v_ref| = {abs(b):.6f}).")
        expect.true(abs(abs(a) - 1) < 1e-6 and a * b > 0,
                    f"Column {i} of U from `{what}` does not pair with row {i} of Vt: u_i must be X v_i / s_i, with the same sign as v_i.")
    gap = float(np.abs(U * sv @ Vt - X).max())
    expect.true(gap <= 1e-10 * float(np.abs(X).max()), f"`U * s @ Vt` differs from X by {gap:.3g}.")
    return U, sv, Vt


@check(
    "svd_from_eigh: the five products' centred returns",
    concept="la.svd",
    feedback="X'X = V S^2 V': its eigenvectors are the right singular vectors and its eigenvalues the squared "
    "singular values. Reverse eigh's ascending order, take square roots, and build each u_i as X v_i / s_i so that "
    "it pairs with its own v_i.",
)
def products(s):
    expect_svd(s, centred_products(), "svd_from_eigh(Fc)")


@check(
    "svd_from_eigh: orthonormal factors, singular values in descending order",
    concept="la.svd",
    feedback="The columns of U and of V are orthonormal, and the singular values come largest first and are never "
    "negative. If they come out ascending, eigh's order was not reversed.",
)
def factors_shape(s):
    rng = np.random.default_rng(20261201)
    X = rng.standard_normal((40, 6)) @ np.diag([3.0, 2.0, 1.5, 1.0, 0.5, 0.1])
    U, sv, Vt = expect_svd(s, X, "svd_from_eigh(a 40 by 6 matrix)")
    expect.true(np.all(np.diff(sv) <= 0) and np.all(sv >= 0), f"The singular values should descend and be non-negative: {sv.round(4)}.")
    expect.true(np.abs(U.T @ U - np.eye(6)).max() < 1e-8 and np.abs(Vt @ Vt.T - np.eye(6)).max() < 1e-10,
                "U should have orthonormal columns and Vt orthonormal rows.")


@check(
    "svd_from_eigh refuses dependent columns",
    category="edge",
    concept="la.svd",
    feedback="A zero singular value leaves u_i = X v_i / s_i undefined: compare the smallest singular value with 1e-8 "
    "times the largest and raise `ValueError`. Clip the eigenvalues at zero before the square root, because rounding "
    "can make a zero eigenvalue slightly negative.",
)
def dependent(s):
    F = centred_products()
    expect.raises(ValueError, s.fn("svd_from_eigh"), np.column_stack([F, F[:, 2]]), what="svd_from_eigh(Fc with SGBE repeated)")
    expect.raises(ValueError, s.fn("svd_from_eigh"), np.column_stack([F, F[:, 0] - F[:, 3]]), what="svd_from_eigh(Fc with MWEI minus KGLD added)")


@check(
    "low_rank: rank r, and the error the discarded singular values predict",
    concept="la.low_rank",
    feedback="Keep the first r terms s_i u_i v_i'. The result has rank r, and its squared distance from X (the sum "
    "of squared differences) equals the sum of the squared singular values left out.",
)
def rank_r(s):
    F = centred_products()
    sv = np.linalg.svd(F, compute_uv=False)
    for r in (1, 3):
        found = np.asarray(s.call("low_rank", F, r), dtype=float)
        expect.true(found.shape == F.shape, f"`low_rank(Fc, {r})` should have shape {F.shape}, not {found.shape}.")
        expect.equal(int(np.linalg.matrix_rank(found)), r, what=f"the rank of low_rank(Fc, {r})")
        expect.close(float(((F - found) ** 2).sum()), float((sv[r:] ** 2).sum()), rel=1e-8,
                     what=f"the squared distance between Fc and low_rank(Fc, {r})")


@check(
    "low_rank with every term is the matrix itself",
    category="edge",
    concept="la.low_rank",
    feedback="With r equal to the number of columns nothing is discarded, so the approximation is X, to rounding.",
)
def full_rank(s):
    F = centred_products()
    found = np.asarray(s.call("low_rank", F, 5), dtype=float)
    expect.true(np.allclose(found, F, rtol=0, atol=1e-15), "`low_rank(Fc, 5)` should give back Fc.")


@check(
    "pseudo_inverse agrees with np.linalg.pinv, with and without a cut-off",
    concept="la.pseudo_inverse",
    feedback="Invert the singular values above rcond times the largest, set the others to zero, and multiply back "
    "as V, then the inverted values, then U'. The result has shape (k, T), the transpose of X's. The cut-off is "
    "relative: returns in per cent rather than decimals must give the same directions kept and dropped.",
)
def matches_pinv(s):
    for scale, rcond, label in [(1.0, 1e-12, "pseudo_inverse(Fc)"), (1.0, 0.05, "pseudo_inverse(Fc, rcond=0.05)"),
                                (100.0, 0.05, "pseudo_inverse(100 * Fc, rcond=0.05)")]:
        F = scale * centred_products()
        found = s.call("pseudo_inverse", F, rcond=rcond)
        found = np.asarray(found, dtype=float)
        expected = np.linalg.pinv(F, rcond)
        expect.true(found.shape == expected.shape, f"`{label}` should have shape {expected.shape}, not {found.shape}.")
        expect.true(np.allclose(found, expected, rtol=1e-8, atol=1e-8 * float(np.abs(expected).max())),
                    f"`{label}` differs from np.linalg.pinv by {np.abs(found - expected).max():.3g}.")


@check(
    "pseudo_inverse: the shortest least-squares solution when columns repeat",
    category="edge",
    concept="la.pseudo_inverse",
    feedback="With two identical columns every split of the weight between them fits equally well. The "
    "pseudo-inverse, with the zero singular value dropped, picks the shortest: an equal split.",
)
def repeated(s):
    F = centred_products()
    X = np.column_stack([F[:, 2], F[:, 2], F[:, 3]])
    y = 0.6 * F[:, 2] + 0.2 * F[:, 3]
    found = np.asarray(s.call("pseudo_inverse", X, rcond=1e-10), dtype=float) @ y
    expect.true(np.allclose(found, [0.3, 0.3, 0.2], rtol=1e-8, atol=1e-10),
                f"`pseudo_inverse(X) @ y` gave {np.round(found, 6).tolist()}; the shortest exact solution is [0.3, 0.3, 0.2].")


@check(
    "Nothing you are given is modified, and no library SVD or pseudo-inverse where you build them",
    category="quality",
    concept="la.svd",
    feedback="`svd_from_eigh` must use `np.linalg.eigh`, not `svd`, and `pseudo_inverse` must invert the singular "
    "values itself rather than call `pinv` or `lstsq`. Neither may write into `X`.",
)
def by_hand(s):
    F = centred_products()
    s.expect_no_mutation("svd_from_eigh", F)
    s.expect_no_mutation("pseudo_inverse", F)
    for name, banned in [("svd_from_eigh", {"svd"}), ("pseudo_inverse", {"pinv", "lstsq"})]:
        node = s.function_node(name)
        if node is None:
            raise CheckFailed(f"I could not find a function called `{name}`.")
        used = {n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)} & banned
        expect.true(not used, f"`{name}` calls {', '.join(sorted(used))}.")


@check(
    "pseudo_inverse gives the QR least-squares solution when the columns are independent",
    category="numerical",
    concept="la.lu_qr",
    feedback="With independent columns and nothing dropped, the pseudo-inverse solution is the ordinary least-squares "
    "solution, the same one B1.7 found by solving R beta = Q' y. If they differ, the singular values or vectors are "
    "being combined in the wrong order.",
)
def matches_qr(s):
    F = centred_products()
    y = F @ np.array([0.5, 0.5, -0.06, 0.01, -0.01]) + 0.001 * np.sin(np.arange(len(F)))
    Q, R = np.linalg.qr(F)
    expected = scipy.linalg.solve_triangular(R, Q.T @ y)
    found = np.asarray(s.call("pseudo_inverse", F), dtype=float) @ y
    expect.true(np.allclose(found, expected, rtol=1e-7, atol=1e-9),
                f"`pseudo_inverse(Fc) @ y` gave {np.round(found, 6).tolist()}; least squares by QR gives {np.round(expected, 6).tolist()}.")
