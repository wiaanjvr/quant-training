import csv

import numpy as np

from qcheck import CheckFailed, check, expect, short

TENORS = ["3M", "6M", "1Y", "2Y", "5Y", "10Y", "30Y"]


def curves(currency):
    with open("yield_curves.csv", encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if row["currency"] == currency]
    value = {(row["date"], row["tenor"]): float(row["yield"]) for row in rows}
    dates = sorted({row["date"] for row in rows})
    return np.array([[value[(d, t)] for t in TENORS] for d in dates])


def compressed(s, Y, r, what):
    result = s.call("compress", Y, r)
    if not (isinstance(result, tuple) and len(result) == 2):
        raise CheckFailed(f"`{what}` should return a pair `(approximation, share)`, but gave {short(result)}.")
    approximation = np.asarray(result[0], dtype=float)
    if approximation.shape != Y.shape:
        raise CheckFailed(f"The approximation from `{what}` has shape {approximation.shape}; it should be {Y.shape}.")
    return approximation, float(result[1])


@check(
    "The dollar curve in one and in two directions",
    concept="la.low_rank",
    feedback="Centre each tenor on its own mean, keep the first r terms s_i u_i v_i' of the SVD, and add the means "
    "back. The share kept is the sum of the first r squared singular values over the sum of all of them.",
)
def dollar(s):
    Y = curves("USD")
    means = Y.mean(axis=0)
    U, sv, Vt = np.linalg.svd(Y - means, full_matrices=False)
    for r in (1, 2):
        approximation, share = compressed(s, Y, r, f"compress(Y, {r})")
        expected = means + U[:, :r] * sv[:r] @ Vt[:r]
        expect.true(np.allclose(approximation, expected, rtol=0, atol=1e-12),
                    f"`compress(Y, {r})` differs from the means plus the best rank-{r} approximation by {np.abs(approximation - expected).max():.3g}.")
        expect.close(share, float((sv[:r] ** 2).sum() / (sv**2).sum()), rel=1e-9, what=f"the share kept by compress(Y, {r})")


@check(
    "Every direction kept gives the curves back, and another currency works too",
    category="edge",
    concept="la.svd",
    feedback="With r equal to the number of tenors nothing is thrown away: the approximation is Y itself and the "
    "share is one. Nothing in the function should assume the dollar curve.",
)
def everything(s):
    for currency in ("ZAR", "EUR"):
        Y = curves(currency)
        approximation, share = compressed(s, Y, 7, f"compress({currency} curves, 7)")
        expect.true(np.allclose(approximation, Y, rtol=0, atol=1e-13), f"`compress({currency} curves, 7)` should give back the curves.")
        expect.close(share, 1.0, tol=1e-12, what=f"the share kept by compress({currency} curves, 7)")


@check(
    "Y is not modified",
    category="quality",
    concept="la.low_rank",
    feedback="Centre into a new array: `Y - Y.mean(axis=0)`, not `Y -= ...`.",
)
def untouched(s):
    s.expect_no_mutation("compress", curves("USD"), 2)
