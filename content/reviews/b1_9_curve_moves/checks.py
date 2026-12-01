import csv

import numpy as np

from qcheck import CheckFailed, check, expect, short

TENORS = ["3M", "6M", "1Y", "2Y", "5Y", "10Y", "30Y"]


def changes(currency):
    with open("yield_curves.csv", encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if row["currency"] == currency]
    value = {(row["date"], row["tenor"]): float(row["yield"]) for row in rows}
    dates = sorted({row["date"] for row in rows})
    Y = np.array([[value[(d, t)] for t in TENORS] for d in dates])
    return np.diff(Y, axis=0)


def reference(D):
    values, V = np.linalg.eigh(np.cov(D, rowvar=False))
    first = V[:, -1] * np.sign(V[:, -1].sum())
    return values[::-1] / values.sum(), first


def result(s, D, what):
    found = s.call("curve_pca", D)
    if not (isinstance(found, tuple) and len(found) == 2):
        raise CheckFailed(f"`{what}` should return a pair `(ratios, first)`, but gave {short(found)}.")
    ratios, first = (np.asarray(x, dtype=float) for x in found)
    if ratios.shape != (7,) or first.shape != (7,):
        raise CheckFailed(f"`{what}` should give two arrays of shape (7,), not {ratios.shape} and {first.shape}.")
    return ratios, first


@check(
    "The dollar curve: shares of variance, largest first",
    concept="la.explained_variance",
    feedback="The components' variances are proportional to the squared singular values of the centred changes, "
    "so each share is a squared singular value over their sum. They come largest first and add up to one.",
)
def shares(s):
    D = changes("USD")
    ratios, first = result(s, D, "curve_pca(changes)")
    expected, _ = reference(D)
    expect.true(np.allclose(ratios, expected, rtol=1e-8, atol=1e-14), f"The shares should be {expected.round(4).tolist()}, not {ratios.round(4).tolist()}.")


@check(
    "The first component: unit length, positive, every tenor the same way",
    concept="la.pca",
    feedback="The first component is the first row of Vt (a unit vector), flipped if its entries add up to a "
    "negative number. For the dollar curve every loading is then positive.",
)
def first_component(s):
    D = changes("USD")
    ratios, first = result(s, D, "curve_pca(changes)")
    _, expected = reference(D)
    expect.true(np.allclose(first, expected, rtol=1e-6, atol=1e-9), f"The first component should be {expected.round(3).tolist()}, not {first.round(3).tolist()}.")


@check(
    "Another currency, and the changes are not modified",
    category="edge",
    concept="la.pca",
    feedback="Nothing in the function should assume the dollar curve, and centring must go into a new array rather "
    "than subtracting in place.",
)
def sterling(s):
    D = changes("GBP")
    ratios, first = result(s, D, "curve_pca(sterling changes)")
    expected_ratios, expected_first = reference(D)
    expect.true(np.allclose(ratios, expected_ratios, rtol=1e-8, atol=1e-14) and np.allclose(first, expected_first, rtol=1e-6, atol=1e-9),
                "`curve_pca` gives the wrong answer for the sterling curve.")
    s.expect_no_mutation("curve_pca", D)
