import ast
import csv

import numpy as np

from qcheck import CheckFailed, check, expect, short


def fx_sigma():
    with open("fx_rates.csv", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    currencies = sorted({row["currency"] for row in rows})
    dates = sorted({row["date"] for row in rows})
    rate = {(row["date"], row["currency"]): float(row["usd_per_unit"]) for row in rows}
    P = np.array([[rate[(d, c)] for c in currencies] for d in dates])
    return np.cov(P[1:] / P[:-1] - 1, rowvar=False)


def pair(s, *args, **kwargs):
    result = s.call("top_eigenpair", *args, **kwargs)
    if not (isinstance(result, tuple) and len(result) == 2):
        raise CheckFailed(f"`top_eigenpair` should return a pair `(value, v)`, but it gave {short(result)}.")
    return float(result[0]), np.asarray(result[1], dtype=float)


@check(
    "Thirty steps find the dollar's direction",
    concept="la.power_iteration",
    feedback="Multiply by Sigma and rescale to unit length, again and again: the top eigenvector's part grows "
    "fastest and the others fade. The Rayleigh quotient v' Sigma v of the final unit vector is the top eigenvalue.",
)
def converges(s):
    S = fx_sigma()
    value, v = pair(s, S, 30, rng=np.random.default_rng(20261201))
    values, V = np.linalg.eigh(S)
    expect.close(value, float(values[-1]), kind="numerical", what="the value from top_eigenpair(Sigma, 30, rng)")
    expect.close(float(abs(v @ V[:, -1])), 1.0, kind="numerical", what="|v . v1|")


@check(
    "A unit vector with a positive sum",
    concept="la.eigen",
    feedback="Rescale to unit length at every step, and flip the final vector's sign if its entries add up to a "
    "negative number: v and -v are the same eigen-direction, and the convention makes results comparable.",
)
def signed(s):
    S = fx_sigma()
    for seed in (1, 2, 3, 4):
        value, v = pair(s, S, 30, rng=np.random.default_rng(seed))
        expect.close(float(np.linalg.norm(v)), 1.0, kind="numerical", what="the length of v")
        expect.true(v.sum() > 0, f"With seed {seed} the entries of v add up to {v.sum():.4g}; flip the sign when the sum is negative.")


@check(
    "Reproducible from the generator, nothing global, no eigen-solver",
    category="quality",
    concept="la.power_iteration",
    feedback="Draw the start from the `rng` you are given, so that a seed reproduces the answer exactly, and "
    "compute by multiplying, not with `np.linalg.eig` or `eigh`.",
)
def reproducible(s):
    s.expect_reproducible("top_eigenpair", fx_sigma(), 1)
    expect.true(not s.uses_global_random(within="top_eigenpair"), "`top_eigenpair` draws from global random state.")
    node = s.function_node("top_eigenpair")
    used = {n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)} & {"eig", "eigh", "eigvals", "eigvalsh", "svd"}
    expect.true(not used, f"`top_eigenpair` calls {', '.join(sorted(used))}.")
