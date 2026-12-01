import csv

import numpy as np

from qcheck import CheckFailed, check, expect, short

FUNDS = ["MWEI", "HAEF", "SGBE", "KGLD"]


def fund_sigma():
    with open("fund_prices.csv", encoding="utf-8", newline="") as handle:
        nav = {(row["date"], row["fund_id"]): float(row["nav"]) for row in csv.DictReader(handle) if row["fund_id"] in FUNDS}
    dates = sorted({d for d, _ in nav})
    P = np.array([[nav[(d, f)] for f in FUNDS] for d in dates])
    return np.cov(P[1:] / P[:-1] - 1, rowvar=False)


def reference(w, Sigma, threshold=0.9):
    values, V = np.linalg.eigh(Sigma)
    parts = values[::-1] * (V[:, ::-1].T @ w) ** 2
    shares = parts / parts.sum()
    return shares, int((np.cumsum(shares) < threshold - 1e-12).sum()) + 1


def result(s, w, Sigma, what, **kwargs):
    found = s.call("bets", w, Sigma, **kwargs)
    if not (isinstance(found, tuple) and len(found) == 2):
        raise CheckFailed(f"`{what}` should return a pair `(shares, count)`, but gave {short(found)}.")
    shares = np.asarray(found[0], dtype=float)
    if shares.shape != (4,):
        raise CheckFailed(f"The shares from `{what}` should have shape (4,), not {shares.shape}.")
    return shares, found[1]


@check(
    "The flagship and the cautious mix",
    concept="la.explained_variance",
    feedback="Each share is an eigenvalue times the squared coordinate of w along its eigenvector, divided by the "
    "portfolio's variance, largest eigenvalue first. Count the leading shares needed to reach the threshold.",
)
def two_mixes(s):
    Sigma = fund_sigma()
    for label, w in [("flagship", np.array([0.40, 0.15, 0.35, 0.10])), ("cautious", np.array([0.20, 0.05, 0.60, 0.15]))]:
        shares, count = result(s, w, Sigma, f"bets({label}, Sigma)")
        expected, expected_count = reference(w, Sigma)
        expect.true(np.allclose(shares, expected, rtol=1e-8, atol=1e-12), f"The {label} shares should be {expected.round(4).tolist()}, not {shares.round(4).tolist()}.")
        expect.equal(int(count), expected_count, what=f"the {label} mix's bets at 90%")


@check(
    "Another threshold, and a long-short portfolio",
    category="edge",
    concept="la.pca",
    feedback="Pass the threshold through to the count. For a long-short portfolio every share is still an eigenvalue "
    "times a square, so none is negative and they add up to one.",
)
def other(s):
    Sigma = fund_sigma()
    w = np.array([0.5, -0.5, 0.3, 0.0])
    shares, count = result(s, w, Sigma, "bets(a long-short mix, Sigma, threshold=0.99)", threshold=0.99)
    expected, expected_count = reference(w, Sigma, 0.99)
    expect.true(np.allclose(shares, expected, rtol=1e-8, atol=1e-12) and (shares >= 0).all(), "The shares of a long-short mix are wrong.")
    expect.equal(int(count), expected_count, what="the long-short mix's bets at 99%")
    cautious = np.array([0.20, 0.05, 0.60, 0.15])
    shares, count = result(s, cautious, Sigma, "bets(cautious, Sigma, threshold=0.5)", threshold=0.5)
    expect.equal(int(count), reference(cautious, Sigma, 0.5)[1], what="the cautious mix's bets at 50%")


@check(
    "Nothing you are given is modified",
    category="quality",
    concept="la.pca",
    feedback="Reverse copies of the eigenvalues and eigenvectors; never write into `w` or `Sigma`.",
)
def untouched(s):
    s.expect_no_mutation("bets", np.array([0.40, 0.15, 0.35, 0.10]), fund_sigma())
