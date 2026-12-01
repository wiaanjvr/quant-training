import numpy as np

from qcheck import check, expect


@check("A million simulated years")
def e1(s):
    expect.true(s.var("n") >= 1_000_000, "set n to 1_000_000 and run again")


@check("nested: the cuts share one number per year")
def e2(s):
    nested = np.asarray(s.var("nested"))
    expect.true(nested.dtype == bool and nested.ndim == 2 and nested.shape[1] == 5,
                "nested should be a True/False array with one column per holding")
    # In the nested world the most likely company (Greywell, column 3) cuts in every year anyone does.
    expect.true(bool((nested.any(axis=1) == nested[:, 3]).all()), "nested should be u < probs with one u per year")


@check("apart: no year has two cuts")
def e3(s):
    apart = np.asarray(s.var("apart"))
    expect.true(apart.dtype == bool and apart.ndim == 2 and apart.shape[1] == 5,
                "apart should be a True/False array with one column per holding")
    expect.true(int(apart.sum(axis=1).max()) <= 1 and apart.any(), "apart should give each company its own slice of [0, 1)")


@check("naive: 31 of 32 outcomes counted as equally likely")
def e4(s):
    expect.close(s.var("naive"), 31 / 32, tol=1e-12, what="naive")
