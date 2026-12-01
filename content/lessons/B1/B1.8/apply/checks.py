import csv

import numpy as np

from qcheck import CheckFailed, check, expect, short

_CACHE = {}
PRODUCTS = ["MWEI", "MWEF", "SGBE", "KGLD", "CPIT"]


def data():
    """F (782, 5) and Halberd's y (782,), read with csv only."""
    if "F" not in _CACHE:
        funds = PRODUCTS + ["HAEF"]
        with open("fund_prices.csv", encoding="utf-8", newline="") as handle:
            nav = {(row["date"], row["fund_id"]): float(row["nav"]) for row in csv.DictReader(handle) if row["fund_id"] in funds}
        dates = sorted({d for d, _ in nav})
        P = np.array([[nav[(d, f)] for f in funds] for d in dates])
        Rt = P[1:] / P[:-1] - 1
        _CACHE["F"], _CACHE["y"] = Rt[:, :5], Rt[:, 5]
    return _CACHE["F"].copy(), _CACHE["y"].copy()


def reference_truncated(F, y, r):
    Fc, yc = F - F.mean(axis=0), y - y.mean()
    U, sv, Vt = np.linalg.svd(Fc, full_matrices=False)
    return Vt[:r].T @ ((U[:, :r].T @ yc) / sv[:r])


def vector(s, name, args, what, k=5, **kwargs):
    found = s.call(name, *args, **kwargs)
    found = np.asarray(found, dtype=float) if found is not None else None
    if found is None or found.shape != (k,):
        raise CheckFailed(f"`{what}` should have shape ({k},), but gave {short(found)}.")
    return found


@check(
    "style_betas: the ordinary regression, on the whole history and on each half",
    concept="la.least_squares",
    feedback="Regress y on a column of ones and the five products, and return the five slopes without the "
    "intercept. The answer should swing between the halves: that is the instability Tobias wants to show.",
)
def ordinary(s):
    F, y = data()
    for rows, label in [(slice(None), "the whole history"), (slice(0, 391), "the first half"), (slice(391, None), "the second half")]:
        found = vector(s, "style_betas", (F[rows], y[rows]), f"style_betas(F, y) on {label}")
        X = np.column_stack([np.ones(len(F[rows])), F[rows]])
        expected = np.linalg.lstsq(X, y[rows], rcond=None)[0][1:]
        expect.true(np.allclose(found, expected, rtol=1e-7, atol=1e-9),
                    f"`style_betas` on {label} gave {found.round(4).tolist()}; the least-squares slopes are {expected.round(4).tolist()}.")


@check(
    "weakest_direction: MWEF minus MWEI, the direction the data barely moves along",
    concept="la.svd",
    feedback="Centre the columns, take the SVD, and return the last singular value with the last row of Vt. Its "
    "entries should be about -0.707 and +0.707 on the two Meridian products (or the reverse) and nearly zero "
    "elsewhere.",
)
def weakest(s):
    F, y = data()
    result = s.call("weakest_direction", F)
    if not (isinstance(result, tuple) and len(result) == 2):
        raise CheckFailed(f"`weakest_direction(F)` should return a pair `(value, v)`, but gave {short(result)}.")
    value, v = float(result[0]), np.asarray(result[1], dtype=float)
    sv = np.linalg.svd(F - F.mean(axis=0), compute_uv=False)
    expect.close(value, float(sv[-1]), rel=1e-8, what="the value from weakest_direction(F)")
    expect.true(v.shape == (5,), f"The vector from `weakest_direction(F)` should have shape (5,), not {v.shape}.")
    expect.close(float(np.linalg.norm(v)), 1.0, kind="numerical", what="the length of v")
    duplicate = np.array([-1.0, 1.0, 0.0, 0.0, 0.0]) / np.sqrt(2)
    expect.true(abs(float(v @ duplicate)) > 0.999, f"The weakest direction should be MWEF minus MWEI, but it is {v.round(3).tolist()}.")


@check(
    "truncated_betas: four directions, an equal split between the Meridian products",
    concept="la.pseudo_inverse",
    feedback="Keep the r largest singular values of the centred F: the slopes are V_r S_r^-1 U_r' applied to the "
    "centred y. With r = 4 the duplicate direction is dropped and MWEI and MWEF get the same slope.",
)
def truncated(s):
    F, y = data()
    found = vector(s, "truncated_betas", (F, y, 4), "truncated_betas(F, y, 4)")
    expected = reference_truncated(F, y, 4)
    expect.true(np.allclose(found, expected, rtol=1e-7, atol=1e-9),
                f"`truncated_betas(F, y, 4)` gave {found.round(6).tolist()}; it should be {expected.round(6).tolist()}.")


@check(
    "truncated_betas with every direction is the ordinary regression",
    category="edge",
    concept="la.pseudo_inverse",
    feedback="With r equal to the number of products nothing is dropped, and the pseudo-inverse solution is the "
    "ordinary least-squares solution: centring and regressing without an intercept gives the same slopes as "
    "regressing with one.",
)
def all_directions(s):
    F, y = data()
    found = vector(s, "truncated_betas", (F, y, 5), "truncated_betas(F, y, 5)")
    X = np.column_stack([np.ones(len(F)), F])
    expect.true(np.allclose(found, np.linalg.lstsq(X, y, rcond=None)[0][1:], rtol=1e-6, atol=1e-8),
                "`truncated_betas(F, y, 5)` should equal the ordinary slopes.")


@check(
    "truncated_betas is stable from one half of the history to the other",
    category="numerical",
    concept="la.conditioning",
    feedback="Centre with the mean of the rows you are given, not of the whole history. On each half the Meridian "
    "slopes should stay within a few hundredths of each other and of 0.525, where the ordinary ones moved by "
    "more than half.",
)
def stable(s):
    F, y = data()
    first = vector(s, "truncated_betas", (F[:391], y[:391], 4), "truncated_betas(F[:391], y[:391], 4)")
    second = vector(s, "truncated_betas", (F[391:], y[391:], 4), "truncated_betas(F[391:], y[391:], 4)")
    for found, rows in [(first, slice(0, 391)), (second, slice(391, None))]:
        expect.true(np.allclose(found, reference_truncated(F[rows], y[rows], 4), rtol=1e-7, atol=1e-9),
                    "On one half of the history, `truncated_betas` differs from the truncated slopes of that half.")
    expect.true(abs(first[0] - second[0]) < 0.05, f"The MWEI slopes on the two halves, {first[0]:.3f} and {second[0]:.3f}, should be close.")


@check(
    "share_kept: what the best rank-r approximations hold",
    concept="la.low_rank",
    feedback="The sum of squared entries of the centred matrix is the sum of its squared singular values, and the "
    "best rank-r approximation keeps the first r of them.",
)
def kept(s):
    F, y = data()
    sv = np.linalg.svd(F - F.mean(axis=0), compute_uv=False)
    for r in (1, 3, 4, 5):
        expect.close(s.call("share_kept", F, r), float((sv[:r] ** 2).sum() / (sv**2).sum()), rel=1e-9, what=f"share_kept(F, {r})")


@check(
    "Nothing you are given is modified",
    category="quality",
    concept="la.svd",
    feedback="Centre into a new array (`F - F.mean(axis=0)`); `F -= ...` writes into the caller's data.",
)
def untouched(s):
    F, y = data()
    s.expect_no_mutation("truncated_betas", F, y, 4)
    s.expect_no_mutation("weakest_direction", F)
    s.expect_no_mutation("share_kept", F, 4)
