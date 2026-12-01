import math
from itertools import product

import numpy as np

from qcheck import check, expect, short

BEFORE = [7, 4, 9, 5, 6, 8, 3, 10, 6, 5, 7, 4]
AFTER = [5, 4, 6, 5, 3, 7, 4, 6, 5, 2, 6, 4]


def exact(before, after):
    d = np.array(after, float) - np.array(before, float)
    signs = np.array(list(product([-1.0, 1.0], repeat=len(d))))
    return d.mean(), float(np.mean(np.abs((signs * d).mean(axis=1)) >= abs(d.mean()) - 1e-12))


def result(s, before, after, seed, label):
    got = s.call("paired_change_test", before, after, 20_000, rng=np.random.default_rng(seed))
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`paired_change_test({label})` should return (mean_change, p), but it returned {short(got)}.")
    return got


@check("The mean change, reproducibly", concept="stat.permutation_tests",
       feedback="After minus before for each desk, then the mean; draw the flips only from `rng`.")
def change(s):
    got = result(s, BEFORE, AFTER, 20261201, "before, after, 20000, default_rng(20261201)")
    expect.close(got[0], exact(BEFORE, AFTER)[0], kind="closed_form", what="paired_change_test(...)[0]")
    expect.true(tuple(got) == tuple(result(s, BEFORE, AFTER, 20261201, "the same seed")), "The same seed gave a different p-value.")
    expect.true(not s.uses_global_random(within="paired_change_test"), "`paired_change_test` draws from global random state instead of `rng`.")


@check("The sign-flip p-value", category="numerical", concept="stat.exchangeability",
       feedback="Flip the sign of each desk's change, not the before and after counts across desks; the exact share over "
       "all 4,096 sign patterns is about 0.02.")
def p_value(s):
    _, want = exact(BEFORE, AFTER)
    got = result(s, BEFORE, AFTER, 20261351, "before, after, 20000, rng")
    expect.estimate(got[1], want, math.sqrt(want * (1 - want) / 20_000) + 1 / 20_001, what="paired_change_test(...)[1]")


@check("Another office, no change at all", category="edge", concept="stat.permutation_tests",
       feedback="When the changes average exactly zero, every sign pattern is at least as extreme and the p-value is 1.")
def no_change(s):
    got = result(s, [3, 5, 4, 6], [4, 4, 5, 5], 20261352, "changes that average zero")
    expect.close(got[1], 1.0, kind="closed_form", what="paired_change_test(changes that average zero)[1]")
