import csv

import numpy as np

from qcheck import CheckFailed, check, expect, short

_CACHE = {}


def data():
    """The sleeve's returns (782, 40) and each day's regime, read with csv only."""
    if "X" not in _CACHE:
        with open("equity_sleeve.csv", encoding="utf-8", newline="") as handle:
            tickers = [row["ticker"] for row in csv.DictReader(handle)]
        with open("prices.csv", encoding="utf-8", newline="") as handle:
            close = {(row["date"], row["ticker"]): float(row["close"]) for row in csv.DictReader(handle) if row["ticker"] in tickers}
        dates = sorted({d for d, _ in close})
        P = np.array([[close[(d, t)] for t in tickers] for d in dates])
        with open("regimes.csv", encoding="utf-8", newline="") as handle:
            regime = {row["date"]: row["regime"] for row in csv.DictReader(handle)}
        _CACHE["X"] = P[1:] / P[:-1] - 1
        _CACHE["labels"] = np.array([regime[d] for d in dates[1:]])
    return _CACHE["X"].copy(), _CACHE["labels"].copy()


def reference(X):
    values, V = np.linalg.eigh(np.cov(X, rowvar=False))
    values, V = values[::-1], V[:, ::-1]
    return values, V * np.sign(V.sum(axis=0))


def by_regime(s, X, labels, what):
    found = s.call("pca_by_regime", X, labels)
    if not isinstance(found, dict):
        raise CheckFailed(f"`{what}` should give a dict, one entry per regime, but gave {short(found)}.")
    expect.equal(sorted(str(k) for k in found), sorted(str(k) for k in np.unique(labels)), what=f"the keys of {what}")
    return {str(k): (np.asarray(v[0], dtype=float), np.asarray(v[1], dtype=float)) for k, v in found.items()}


@check(
    "pca_by_regime: each regime's variances, from its own days",
    concept="la.pca",
    feedback="Select a regime's rows with a boolean mask, centre them on their own means, and decompose: the "
    "variances are that regime's covariance eigenvalues, largest first, with ddof=1.",
)
def variances(s):
    X, labels = data()
    found = by_regime(s, X, labels, "pca_by_regime(X, labels)")
    for regime in np.unique(labels):
        expected, _ = reference(X[labels == regime])
        values = found[str(regime)][0]
        expect.true(values.shape == (40,) and np.allclose(values, expected, rtol=1e-8, atol=1e-16),
                    f"The variances for the {regime} regime differ from its covariance matrix's eigenvalues.")


@check(
    "pca_by_regime: components are eigenvectors, in columns, signed by the convention",
    concept="la.pca",
    feedback="Components are the rows of Vt put in columns, each of unit length, flipped when its loadings add up to "
    "a negative number. Each column must be an eigenvector of that regime's covariance matrix.",
)
def components(s):
    X, labels = data()
    found = by_regime(s, X, labels, "pca_by_regime(X, labels)")
    for regime in np.unique(labels):
        rows = X[labels == regime]
        values, V = found[str(regime)]
        Sigma = np.cov(rows, rowvar=False)
        expect.true(V.shape == (40, 40) and np.abs(Sigma @ V[:, :5] - V[:, :5] * values[:5]).max() < 1e-12,
                    f"The leading components for the {regime} regime are not eigenvectors in columns.")
        expect.true(V[:, 0].sum() > 0, f"The first component for the {regime} regime should have loadings adding up to a positive number.")


@check(
    "The first component's share of the variance rises with stress",
    category="numerical",
    concept="la.explained_variance",
    feedback="The share is the first variance over the sum of all of them, regime by regime: about 0.20 in bull and "
    "calm spells, 0.32 in the bear market and 0.54 in the high-volatility spells.",
)
def shares(s):
    X, labels = data()
    found = by_regime(s, X, labels, "pca_by_regime(X, labels)")
    for regime in np.unique(labels):
        expected, _ = reference(X[labels == regime])
        values = found[str(regime)][0]
        expect.close(float(values[0] / values.sum()), float(expected[0] / expected.sum()), rel=1e-8,
                     what=f"the first component's share in the {regime} regime")


@check(
    "alignment: the market component survives every regime",
    concept="la.pca_interpretation",
    feedback="For each of the first k components take the dot product of the two unit vectors and its absolute "
    "value, so that a flipped sign does not count as a change. The first component lines up at 0.98 or better "
    "in every regime.",
)
def aligned(s):
    X, labels = data()
    _, full = reference(X)
    for regime in np.unique(labels):
        _, V = reference(X[labels == regime])
        found = np.asarray(s.call("alignment", full, V, 5), dtype=float)
        expected = np.abs((full[:, :5] * V[:, :5]).sum(axis=0))
        expect.true(found.shape == (5,) and np.allclose(found, expected, rtol=1e-9, atol=1e-12),
                    f"`alignment(full, {regime}, 5)` gave {np.round(found, 3).tolist()}; expected {expected.round(3).tolist()}.")
        expect.true(found[0] > 0.98, f"The first component's alignment in the {regime} regime is {found[0]:.3f}.")


@check(
    "subspace_overlap: components 2 to 5, full sample against each regime",
    concept="la.pca_interpretation",
    feedback="With orthonormal columns A and B, the singular values of A'B are the cosines of the principal angles, "
    "and their squares add up to the sum of the squared entries of A'B. Divide by the number of columns for the mean.",
)
def overlap(s):
    X, labels = data()
    _, full = reference(X)
    columns = [1, 2, 3, 4]
    for regime in np.unique(labels):
        _, V = reference(X[labels == regime])
        cosines = np.linalg.svd(full[:, columns].T @ V[:, columns], compute_uv=False)
        expect.close(s.call("subspace_overlap", full, V, columns), float((cosines**2).mean()), rel=1e-9,
                     what=f"subspace_overlap(full, {regime}, [1, 2, 3, 4])")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.svd",
    feedback="A hidden case rotates a group of components and negates some columns. The overlap of a space with a "
    "rotated copy of itself is exactly 1, while the component-by-component alignment can be far below 1; and "
    "negating any column changes neither measure.",
)
def rotated(s):
    X, labels = data()
    _, full = reference(X)
    Q, _ = np.linalg.qr(np.random.default_rng(20261209).standard_normal((4, 4)))
    turned = full.copy()
    turned[:, 1:5] = full[:, 1:5] @ Q
    expect.close(s.call("subspace_overlap", full, turned, [1, 2, 3, 4]), 1.0, tol=1e-10, what="subspace_overlap(...)")
    flipped = full.copy()
    flipped[:, [0, 2]] *= -1
    expect.true(np.allclose(np.asarray(s.call("alignment", full, flipped, 5), dtype=float), 1.0, atol=1e-12), "alignment(...) changed when columns were negated.")
    expect.close(s.call("subspace_overlap", full, flipped, [0, 1, 2]), 1.0, tol=1e-10, what="subspace_overlap(...)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="se.reproducibility",
    feedback="A hidden case uses other labels: two halves of the history, labelled by numbers. Every distinct label "
    "gets its own entry, whatever its type, and each is computed only from its own days, centred on their own means.",
)
def other_labels(s):
    X, _ = data()
    labels = np.where(np.arange(len(X)) < 391, 1, 2)
    found = s.call("pca_by_regime", X, labels)
    if not isinstance(found, dict) or sorted(found) != [1, 2]:
        raise CheckFailed(f"`pca_by_regime(...)` should have the keys 1 and 2, but gave {short(found)}.")
    for label, rows in [(1, slice(0, 391)), (2, slice(391, None))]:
        expected, V = reference(X[rows])
        values, components = (np.asarray(x, dtype=float) for x in found[label])
        expect.true(np.allclose(values, expected, rtol=1e-8, atol=1e-16), "The variances for a half differ from that half's eigenvalues.")
        expect.true(abs(float(components[:, 0] @ V[:, 0]) - 1) < 1e-9, "The first component for a half differs from that half's.")
