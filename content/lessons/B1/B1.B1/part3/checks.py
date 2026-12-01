import csv
import math

import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect, short

_CACHE = {}
PROFILES = ["conservative", "balanced", "growth"]
FIELDS = {"conservative_market_normal": "number", "conservative_market_stress": "number",
          "conservative_bets_normal": "number", "conservative_bets_stress": "number",
          "most_market_bound": tuple(PROFILES), "stress_repaired": "bool", "memo": "text"}


def estimate(X, floor=1e-6):
    frame = pd.DataFrame(X)
    C, vol = frame.corr().to_numpy(), frame.std().to_numpy()
    values, V = np.linalg.eigh(C)
    repaired = bool(values[0] < floor)
    if repaired:
        B = (V * np.maximum(values, floor)) @ V.T
        d = np.sqrt(np.diag(B))
        C = B / d[:, None] / d[None, :]
    return C * vol[:, None] * vol[None, :], repaired


def inputs():
    """The models' weights and the normal and stress estimates, rebuilt from the files with csv only."""
    if "W" not in _CACHE:
        with open("equity_sleeve.csv", encoding="utf-8", newline="") as handle:
            sectors_of = [row["sector"] for row in csv.DictReader(handle)]
        targets = {}
        with open("model_portfolios.csv", encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                targets.setdefault(row["risk_profile"], {})[row["sector"]] = float(row["target_weight"])
        W = np.array([[targets[p].get(s, 0.0) / sectors_of.count(s) for s in sectors_of] for p in PROFILES])
        with open("sleeve_history.csv", encoding="utf-8", newline="") as handle:
            reader = csv.reader(handle)
            next(reader)
            rows = list(reader)
        X = np.array([[float(v) if v else math.nan for v in row[1:]] for row in rows])
        with open("regimes.csv", encoding="utf-8", newline="") as handle:
            regime = {row["date"]: row["regime"] for row in csv.DictReader(handle)}
        stress = np.array([regime[row[0]] == "high_volatility" for row in rows])
        normal, _ = estimate(X)
        stressed, repaired = estimate(X[stress])
        _CACHE.update(W=W, normal=normal, stress=stressed, repaired=repaired)
    return _CACHE


def reference_split(W, Sigma):
    values, V = np.linalg.eigh(Sigma)
    values, V = values[::-1], V[:, ::-1]
    parts = values * (np.atleast_2d(W) @ V) ** 2
    return values, parts / parts.sum(axis=1, keepdims=True)


def reference_bets(shares, threshold=0.9):
    return (np.cumsum(shares, axis=1) < threshold - 1e-12).sum(axis=1) + 1


def grouped(values, shares, tol=1e-9):
    """Add up shares over groups of equal eigenvalues: within a repeated eigenvalue only the group total is defined."""
    groups, totals = [], []
    for value, share in zip(values, shares):
        if groups and abs(groups[-1] - value) <= tol * max(abs(value), 1e-300):
            totals[-1] += share
        else:
            groups.append(value)
            totals.append(share)
    return np.array(totals)


def split(s, W, Sigma, what):
    found = s.call("variance_by_component", W, Sigma)
    found = np.asarray(found, dtype=float) if found is not None else None
    shape = (np.atleast_2d(W).shape[0], Sigma.shape[0])
    if found is None or found.shape != shape:
        raise CheckFailed(f"`{what}` should have shape {shape}, one row per model and one column per component, but gave {short(found)}.")
    return found


@check(
    "principal_components: eigenvalues largest first, signed unit eigenvectors in columns",
    concept="la.pca",
    feedback="`np.linalg.eigh` returns eigenvalues in ascending order with eigenvectors as columns: reverse both, and "
    "flip each column whose entries add up to a negative number.",
)
def components(s):
    data = inputs()
    Sigma = data["normal"]
    result = s.call("principal_components", Sigma)
    if not (isinstance(result, tuple) and len(result) == 2):
        raise CheckFailed(f"`principal_components(Sigma)` should return `(variances, components)`, but gave {short(result)}.")
    values, V = (np.asarray(x, dtype=float) for x in result)
    expected = np.linalg.eigvalsh(Sigma)[::-1]
    expect.true(values.shape == (40,) and np.allclose(values, expected, rtol=1e-9, atol=1e-18), "The variances should be the eigenvalues, largest first.")
    expect.true(V.shape == (40, 40) and np.abs(Sigma @ V - V * values).max() < 1e-14, "The columns of `components` are not eigenvectors for the variances in order.")
    sums = V.sum(axis=0)
    decided = np.abs(sums) > 0.25
    expect.true(np.all(sums[decided] > 0), "Components whose entries add up to a clearly non-zero number should add up to a positive one.")


@check(
    "variance_by_component: the three models on the normal estimate",
    concept="la.explained_variance",
    feedback="Model i's variance along component k is lambda_k (v_k' w_i)^2. Divide by the model's variance so that "
    "each row adds up to one; the first column is the market's share: about 0.87, 0.98 and 0.95.",
)
def normal_split(s):
    data = inputs()
    found = split(s, data["W"], data["normal"], "variance_by_component(W, Sigma_normal)")
    values, expected = reference_split(data["W"], data["normal"])
    expect.true(np.allclose(found.sum(axis=1), 1.0, atol=1e-10) and (found >= -1e-12).all(), "Each row should be non-negative and add up to one.")
    for i, profile in enumerate(PROFILES):
        expect.close(float(found[i, 0]), float(expected[i, 0]), rel=1e-8, what=f"the {profile} model's share on the first component")
        expect.true(np.allclose(found[i], expected[i], rtol=1e-6, atol=1e-10), f"The {profile} model's split differs from lambda_k (v_k' w)^2 over w' Sigma w.")


@check(
    "variance_by_component: the stress estimate",
    category="numerical",
    concept="la.explained_variance",
    feedback="The same split on the repaired stress matrix. Its smallest eigenvalues are tiny and nearly equal, so "
    "only the large components are well defined; the first should carry about 95%, 99% and 98% of the three models' variance.",
)
def stress_split(s):
    data = inputs()
    found = split(s, data["W"], data["stress"], "variance_by_component(W, Sigma_stress)")
    _, expected = reference_split(data["W"], data["stress"])
    for i, profile in enumerate(PROFILES):
        expect.close(float(found[i, 0]), float(expected[i, 0]), rel=1e-8, what=f"the {profile} model's share on the first component in stress")
        expect.true(np.allclose(found[i, :10], expected[i, :10], rtol=1e-6, atol=1e-9), f"The {profile} model's stress split differs on the leading components.")


@check(
    "bets_needed: leading components to 90%, model by model",
    concept="la.explained_variance",
    feedback="Add up each row's shares in component order and count how many it takes to reach the threshold, "
    "allowing 1e-12 for rounding: on the normal estimate 3, 1 and 1; on the stress estimate 1, 1 and 1.",
)
def bets(s):
    data = inputs()
    for label in ("normal", "stress"):
        _, shares = reference_split(data["W"], data[label])
        found = np.asarray(s.call("bets_needed", shares), dtype=int)
        expect.equal(found.tolist(), reference_bets(shares).tolist(), what=f"bets_needed(shares) on the {label} estimate")


@check(
    "FINDINGS: the conservative model's market share and bets, from your own functions",
    concept="la.pca_interpretation",
    feedback="Run `variance_by_component` on both estimates; the conservative model is row 0. Its market share is "
    "the first column, and its bets come from `bets_needed` at 0.9.",
)
def findings_conservative(s):
    found = s.findings(FIELDS, min_words=40)
    data = inputs()
    for label in ("normal", "stress"):
        mine = split(s, data["W"], data[label], f"variance_by_component(W, Sigma_{label})")
        expect.close(found[f"conservative_market_{label}"], float(mine[0, 0]), rel=1e-6, what=f"FINDINGS['conservative_market_{label}']")
        _, expected = reference_split(data["W"], data[label])
        expect.close(found[f"conservative_market_{label}"], float(expected[0, 0]), rel=1e-6, what=f"FINDINGS['conservative_market_{label}'] against the firm's figure")
        expect.equal(int(round(found[f"conservative_bets_{label}"])), int(reference_bets(expected)[0]), what=f"FINDINGS['conservative_bets_{label}']")


@check(
    "FINDINGS: the most market-bound model, and the repair",
    concept="la.pca_interpretation",
    feedback="The most market-bound profile has the largest first-component share on the normal estimate. The "
    "stress estimate's pairwise correlation matrix had negative eigenvalues, which is what part 1's flag records.",
)
def findings_other(s):
    found = s.findings(FIELDS, min_words=40)
    data = inputs()
    _, expected = reference_split(data["W"], data["normal"])
    expect.equal(found["most_market_bound"], PROFILES[int(np.argmax(expected[:, 0]))], what="FINDINGS['most_market_bound']")
    expect.equal(bool(found["stress_repaired"]), bool(data["repaired"]), what="FINDINGS['stress_repaired']")


@check(
    "Nothing you are given is modified",
    category="quality",
    concept="la.pca",
    feedback="Reverse and sign copies of the eigen-decomposition; never write into `W`, `Sigma` or `shares`.",
)
def untouched(s):
    data = inputs()
    s.expect_no_mutation("variance_by_component", data["W"], data["normal"])
    _, shares = reference_split(data["W"], data["normal"])
    s.expect_no_mutation("bets_needed", shares)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.symmetric_eigen",
    feedback="A hidden case uses assets with one volatility and one correlation, so all but one eigenvalue are "
    "equal. Within a repeated eigenvalue the eigenvectors are not unique, so only the share over the whole group is "
    "defined: rely on eigenvalues, squares and sums, never on particular eigenvector entries. Their loadings can add "
    "up to exactly zero, and a sign convention must never multiply a component by `np.sign(0)`, which is zero.",
)
def repeated(s):
    n, rho, sigma = 6, 0.4, 0.015
    C = np.full((n, n), rho)
    np.fill_diagonal(C, 1.0)
    Sigma = C * sigma**2
    W = np.array([[1 / 6] * 6, [0.4, 0.3, 0.1, 0.1, 0.05, 0.05], [1.0, 0, 0, 0, 0, 0]])
    found = split(s, W, Sigma, "variance_by_component(...)")
    values, expected = reference_split(W, Sigma)
    for i in range(3):
        expect.true(np.allclose(grouped(values, found[i]), grouped(values, expected[i]), atol=1e-10), "The grouped shares differ.")
    expect.close(float(found[2, 0]), (1 + (n - 1) * rho) / n, rel=1e-9, what="variance_by_component(...) for a single asset")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.quadratic_forms",
    feedback="A hidden case passes a long-short portfolio. Each share is an eigenvalue times a square, so none is "
    "negative and they still add up to one; reversing every weight changes nothing.",
)
def long_short(s):
    data = inputs()
    w = data["W"][2] - data["W"][0]
    first = split(s, w[None, :], data["normal"], "variance_by_component(...)")
    flipped = split(s, -w[None, :], data["normal"], "variance_by_component(...)")
    _, expected = reference_split(w, data["normal"])
    expect.true(np.allclose(first, expected, rtol=1e-6, atol=1e-10) and np.allclose(first, flipped, atol=1e-12),
                "The split of a long-short portfolio is wrong, or changes when every weight is reversed.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.explained_variance",
    feedback="Hidden cases pass other thresholds and shares that reach a threshold exactly at a component. The "
    "count stops at the first component whose running total reaches the threshold, and a threshold of one needs "
    "every component.",
)
def thresholds(s):
    shares = np.array([[0.5, 0.2, 0.15, 0.1, 0.05], [0.9, 0.05, 0.03, 0.01, 0.01]])
    expect.equal(np.asarray(s.call("bets_needed", shares, 0.85), dtype=int).tolist(), [3, 1], what="bets_needed(shares, 0.85)")
    expect.equal(np.asarray(s.call("bets_needed", shares, 1.0), dtype=int).tolist(), [5, 5], what="bets_needed(shares, 1.0)")
    expect.equal(np.asarray(s.call("bets_needed", shares, 0.5), dtype=int).tolist(), [1, 1], what="bets_needed(shares, 0.5)")
