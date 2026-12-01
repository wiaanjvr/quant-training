import csv

import numpy as np

from qcheck import CheckFailed, check, expect, short

TARGET = np.array([0.60, 0.30, 0.10])


def factsheet_matrix(funds=None):
    with open("factsheets.csv", encoding="utf-8", newline="") as handle:
        rows = {row["fund_id"]: row for row in csv.DictReader(handle)}
    funds = funds or list(rows)
    return np.array([[float(rows[f][c]) for f in funds] for c in ("equity", "bonds", "cash")]), funds


def mix(s, A, b, what, **kwargs):
    found = s.call("smallest_mix", A, b, **kwargs)
    found = np.asarray(found, dtype=float) if found is not None else None
    if found is None or found.shape != (A.shape[1],):
        raise CheckFailed(f"`{what}` should have one weight per fund, shape {(A.shape[1],)}, but gave {short(found)}.")
    return found


def switches(s, A, what, **kwargs):
    found = s.call("neutral_switches", A, **kwargs)
    found = np.asarray(found, dtype=float) if found is not None else None
    if found is None or found.ndim != 2 or found.shape[0] != A.shape[1]:
        raise CheckFailed(f"`{what}` should have one row per fund and one column per switch, but gave {short(found)}.")
    return found


@check(
    "numerical_rank: the approved list has three genuinely different directions",
    concept="la.svd",
    feedback="Count the singular values above rtol times the largest. Eight funds described by three asset classes "
    "can span at most three dimensions, and identical share classes add nothing.",
)
def rank(s):
    A, funds = factsheet_matrix()
    expect.equal(s.call("numerical_rank", A), 3, what="numerical_rank(the approved list)")
    twins, _ = factsheet_matrix(["OBA", "OBI"])
    expect.equal(s.call("numerical_rank", twins), 1, what="numerical_rank(the two Otterburn classes alone)")


@check(
    "smallest_mix: 60/30/10 over the whole approved list",
    concept="la.pseudo_inverse",
    feedback="Every exact mix hits the target; the pseudo-inverse picks the one with the smallest sum of squared "
    "weights. It should reproduce the target exactly and agree with np.linalg.pinv(A) @ b.",
)
def approved(s):
    A, funds = factsheet_matrix()
    found = mix(s, A, TARGET, "smallest_mix(A, [0.60, 0.30, 0.10])")
    expected = np.linalg.pinv(A) @ TARGET
    expect.true(np.allclose(found, expected, rtol=1e-9, atol=1e-12),
                f"`smallest_mix` gave {dict(zip(funds, found.round(4)))}; the smallest exact mix is {dict(zip(funds, expected.round(4)))}.")
    expect.true(float(np.abs(A @ found - TARGET).max()) < 1e-12, "The smallest mix should hit 60/30/10 exactly.")


@check(
    "neutral_switches: orthonormal, and changing no exposure",
    concept="la.svd",
    feedback="The right singular vectors whose singular values count as zero span the null space of A: every "
    "change d with A d = 0. Take them from the full SVD (`full_matrices=True`), as columns.",
)
def null_space(s):
    A, funds = factsheet_matrix()
    N = switches(s, A, "neutral_switches(A)")
    expect.equal(N.shape, (8, 5), what="neutral_switches(A).shape")
    expect.true(np.abs(N.T @ N - np.eye(5)).max() < 1e-10, "The columns of neutral_switches(A) are not orthonormal.")
    expect.true(np.abs(A @ N).max() < 1e-12, f"A @ neutral_switches(A) should be zero; its largest entry is {np.abs(A @ N).max():.3g}.")


@check(
    "The smallest mix has no component along any neutral switch",
    category="numerical",
    concept="la.orthogonality",
    feedback="Adding a neutral switch to a mix changes no exposure but makes the weights longer, because the "
    "switches are orthogonal to the smallest mix. If your mix has a component along a switch, it is not the "
    "smallest.",
)
def orthogonal(s):
    A, funds = factsheet_matrix()
    w = mix(s, A, TARGET, "smallest_mix(A, b)")
    N = switches(s, A, "neutral_switches(A)")
    if N.shape[1] == 0:
        raise CheckFailed("`neutral_switches(A)` returned no switches, so there is nothing to compare the mix with. "
                          "Eight funds and three asset classes leave five.")
    expect.true(np.abs(N.T @ w).max() < 1e-12, f"The smallest mix has a component of {np.abs(N.T @ w).max():.3g} along a neutral switch.")


@check(
    "Nothing you are given is modified",
    category="quality",
    concept="la.svd",
    feedback="Decompose and compute into new arrays; never write into `A` or `b`.",
)
def untouched(s):
    A, funds = factsheet_matrix()
    s.expect_no_mutation("smallest_mix", A, TARGET.copy())
    s.expect_no_mutation("neutral_switches", A)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.pseudo_inverse",
    feedback="A hidden case lists two identical share classes with other funds. Every split between identical "
    "columns fits equally well, and the smallest sum of squares splits them equally.",
)
def twins(s):
    A, funds = factsheet_matrix(["KCF", "OBA", "OBI", "FGE", "WSB"])
    found = mix(s, A, TARGET, "smallest_mix(...)")
    expect.true(abs(found[1] - found[2]) < 1e-10 and np.abs(A @ found - TARGET).max() < 1e-12,
                "Two identical share classes should receive equal weights, and the target should still be met.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.least_squares",
    feedback="A hidden case has a target that no mix can hit, from funds that are themselves dependent. The answer "
    "is then the shortest of the least-squares solutions: closest first, smallest second. The switches still span "
    "the null space.",
)
def unreachable(s):
    A, funds = factsheet_matrix(["OBA", "OBI"])
    found = mix(s, A, TARGET, "smallest_mix(...)")
    expected = np.linalg.lstsq(A, TARGET, rcond=None)[0]
    expect.true(np.allclose(found, expected, rtol=1e-9, atol=1e-12), "The closest, shortest mix was not found.")
    N = switches(s, A, "neutral_switches(...)")
    expect.true(N.shape == (2, 1) and abs(abs(float(N[:, 0] @ np.array([1.0, -1.0]) / np.sqrt(2))) - 1) < 1e-10,
                "For two identical funds the only neutral switch is one out of the other.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.conditioning",
    feedback="A hidden case uses a nearly dependent list with a coarse tolerance, and gives the factsheets and the "
    "target in per cent. Singular values at or below rtol times the largest must be dropped, and because the "
    "tolerance is relative, the rank, the switches and the weights must not depend on the units.",
)
def per_cent(s):
    A, funds = factsheet_matrix(["OBA", "OBI", "FGE", "WSB"])
    for rtol in (1e-10, 0.01):
        expected = np.linalg.pinv(A, rtol) @ TARGET
        found = mix(s, 100 * A, 100 * TARGET, "smallest_mix(...)", rtol=rtol)
        expect.true(np.allclose(found, expected, rtol=1e-8, atol=1e-10), "The weights are wrong for this tolerance, or change with the units.")
        expect.equal(s.call("numerical_rank", 100 * A, rtol=rtol), s.call("numerical_rank", A, rtol=rtol), what="numerical_rank(...)")
    expect.equal(s.call("numerical_rank", A, rtol=0.01), 2, what="numerical_rank(...)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.linear_systems",
    feedback="A hidden case is a square system with a unique answer: the smallest mix is then the solution of "
    "A w = b, and there are no neutral switches, an array with zero columns.",
)
def square(s):
    A, funds = factsheet_matrix(["KCF", "OBA", "FGE"])
    found = mix(s, A, TARGET, "smallest_mix(...)")
    expect.true(np.allclose(found, np.linalg.solve(A, TARGET), rtol=1e-9, atol=1e-12), "The unique solution was not found.")
    expect.equal(switches(s, A, "neutral_switches(...)").shape, (3, 0), what="neutral_switches(...).shape")
