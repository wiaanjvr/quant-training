import ast
import csv

import numpy as np

from qcheck import CheckFailed, check, expect, short

_CACHE = {}


def sleeve_returns():
    """The forty sleeve names' daily returns, read with csv only: (782, 40)."""
    if "X" not in _CACHE:
        with open("equity_sleeve.csv", encoding="utf-8", newline="") as handle:
            tickers = [row["ticker"] for row in csv.DictReader(handle)]
        with open("prices.csv", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        close = {(row["date"], row["ticker"]): float(row["close"]) for row in rows if row["ticker"] in tickers}
        dates = sorted({d for d, _ in close})
        P = np.array([[close[(d, t)] for t in tickers] for d in dates])
        _CACHE["X"] = P[1:] / P[:-1] - 1
    return _CACHE["X"].copy()


def decomposition(s, X, what):
    result = s.call("pca", X)
    if not (isinstance(result, tuple) and len(result) == 3):
        raise CheckFailed(f"`{what}` should return `(variances, components, scores)`, but gave {short(result)}.")
    variances, components, scores = (np.asarray(x, dtype=float) for x in result)
    T, n = X.shape
    if variances.shape != (n,) or components.shape != (n, n) or scores.shape != (T, n):
        raise CheckFailed(f"`{what}` gave shapes {variances.shape}, {components.shape} and {scores.shape}; they should be "
                          f"{(n,)}, {(n, n)} and {(T, n)}.")
    return variances, components, scores


@check(
    "pca: the variances are the covariance matrix's eigenvalues, largest first",
    concept="la.pca",
    feedback="The components' variances are the squared singular values of the centred returns divided by T - 1: "
    "the eigenvalues of the sample covariance matrix. `np.linalg.svd` already returns them largest first.",
)
def variances_match(s):
    X = sleeve_returns()
    variances, components, scores = decomposition(s, X, "pca(X)")
    expected = np.linalg.eigvalsh(np.cov(X, rowvar=False))[::-1]
    bad = ~np.isclose(variances, expected, rtol=1e-8, atol=1e-16)
    if bad.any():
        k = int(np.argmax(bad))
        expect.close(float(variances[k]), float(expected[k]), rel=1e-8, what=f"variance {k} from pca(X)")


@check(
    "pca: unit components in columns, signed by the convention where it decides",
    concept="la.pca",
    feedback="The components are the rows of Vt, put in columns with `Vt.T`, each of unit length. Flip a component "
    "when its entries add up to a negative number. Each column must be an eigenvector of the covariance matrix for "
    "its variance.",
)
def components_match(s):
    X = sleeve_returns()
    variances, components, scores = decomposition(s, X, "pca(X)")
    Sigma = np.cov(X, rowvar=False)
    expect.true(np.abs(np.linalg.norm(components, axis=0) - 1).max() < 1e-10, "Every component should have unit length.")
    residual = float(np.abs(Sigma @ components - components * variances).max())
    expect.true(residual < 1e-12, f"The columns of `components` are not eigenvectors for `variances`: Sigma v - lambda v is off by {residual:.3g}. "
                "Are the components in rows instead of columns?")
    sums = components.sum(axis=0)
    decided = np.abs(sums) > 0.25
    expect.true(bool(decided[0]) and np.all(sums[decided] > 0),
                f"Components whose entries add up to a clearly non-zero number should add up to a positive one; sums: {sums[:6].round(3)}.")


@check(
    "pca: the scores are the centred returns along each component",
    category="numerical",
    concept="la.pca",
    feedback="Scores are `centred @ components`: uncorrelated with each other, each with sample variance equal to its "
    "component's variance. Multiplying back, `scores @ components.T`, gives the centred returns.",
)
def scores_match(s):
    X = sleeve_returns()
    variances, components, scores = decomposition(s, X, "pca(X)")
    centred = X - X.mean(axis=0)
    expect.true(np.abs(scores - centred @ components).max() < 1e-14, "`scores` should be `centred @ components`.")
    S = np.cov(scores, rowvar=False)
    expect.true(np.abs(S - np.diag(variances)).max() < 1e-12, "The scores should be uncorrelated, each with variance equal to its component's.")
    expect.true(np.abs(scores @ components.T - centred).max() < 1e-14, "`scores @ components.T` should give back the centred returns.")


@check(
    "pca: the same answer twice, and the same answer after shuffling the days",
    category="quality",
    concept="se.reproducibility",
    feedback="PCA does not depend on the order of the days, and with the sign convention it does not depend on the "
    "solver's arbitrary signs either. Components whose sum is clearly non-zero must come back identical.",
)
def reproducible(s):
    X = sleeve_returns()
    _, first, _ = decomposition(s, X, "pca(X)")
    order = np.random.default_rng(20261201).permutation(len(X))
    _, shuffled, _ = decomposition(s, X[order], "pca(X with its days shuffled)")
    decided = np.abs(first.sum(axis=0)) > 0.25
    expect.true(np.allclose(first[:, decided], shuffled[:, decided], rtol=0, atol=1e-9),
                "Shuffling the days changed the sign or the direction of a component whose sign the convention decides.")


@check(
    "explained_ratio and components_needed on the forty",
    concept="la.explained_variance",
    feedback="The shares are the variances over their total. The number needed is the first count of leading "
    "components whose cumulative share reaches the threshold: for these forty names, 18 for 80% and 25 for 90%.",
)
def needed(s):
    X = sleeve_returns()
    values = np.linalg.eigvalsh(np.cov(X, rowvar=False))[::-1]
    ratio = np.asarray(s.call("explained_ratio", values), dtype=float)
    expect.true(ratio.shape == values.shape and np.allclose(ratio, values / values.sum(), rtol=1e-12), "`explained_ratio` should be variances over their total.")
    cumulative = np.cumsum(values / values.sum())
    for threshold in (0.5, 0.8, 0.9):
        expect.equal(s.call("components_needed", values, threshold), int(np.searchsorted(cumulative, threshold) + 1),
                     what=f"components_needed(variances, {threshold})")


@check(
    "components_needed at the edges",
    category="edge",
    concept="la.explained_variance",
    feedback="A threshold the first component already reaches needs one component; a threshold of exactly 1 needs "
    "all of them, even though rounding can leave the cumulative sum a hair below 1; and a threshold equal to a "
    "cumulative share is reached at that component, not the next.",
)
def edges(s):
    expect.equal(s.call("components_needed", np.array([0.5, 0.2, 0.15, 0.1, 0.05]), 0.3), 1, what="components_needed([0.5, 0.2, 0.15, 0.1, 0.05], 0.3)")
    expect.equal(s.call("components_needed", np.array([0.5, 0.2, 0.15, 0.1, 0.05]), 0.85), 3, what="components_needed([0.5, 0.2, 0.15, 0.1, 0.05], 0.85)")
    thirds = np.array([0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1]) / 3
    expect.equal(s.call("components_needed", thirds, 1.0), 10, what="components_needed(ten equal variances, 1.0)")


@check(
    "Built from the SVD, and nothing you are given is modified",
    category="quality",
    concept="la.svd",
    feedback="`np.cov`, `eig` and `eigh` are what the checks use to judge `pca`. The point is the SVD route: no "
    "covariance matrix formed at all. Centre into a new array rather than subtracting in place.",
)
def by_svd(s):
    s.expect_no_mutation("pca", sleeve_returns())
    node = s.function_node("pca")
    if node is None:
        raise CheckFailed("I could not find a function called `pca`.")
    used = {n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)} & {"cov", "eig", "eigh", "eigvals", "eigvalsh"}
    expect.true(not used, f"`pca` calls {', '.join(sorted(used))}.")
    expect.true(s.uses_call("svd", within="pca"), "`pca` should take the SVD of the centred returns.")
