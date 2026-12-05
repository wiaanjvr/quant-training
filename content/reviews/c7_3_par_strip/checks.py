import numpy as np

from qcheck import check, expect, short


def ref(par):
    a = np.zeros((len(par), len(par)))
    for i, c in enumerate(par):
        a[i, : i + 1] = c
        a[i, i] = 1 + c
    return list(np.linalg.solve(a, np.ones(len(par))))


@check("The Lindqvist quotes", concept="fi.bootstrapping",
       feedback="Each par bond is worth 1: c x (earlier factors) + (1 + c) x P(T) = 1. Solve for P(T) using the factors already found.")
def quotes(s):
    got = s.call("bootstrap_annual", [0.0236, 0.0260, 0.0278])
    expect.seq_close(got, ref([0.0236, 0.0260, 0.0278]), tol=1e-12, what="bootstrap_annual([0.0236, 0.0260, 0.0278])")


@check("A flat par curve", category="edge", concept="fi.bootstrapping",
       feedback="When every par yield is y, every factor is (1 + y) ** -T: check your loop gives exactly that.")
def flat(s):
    got = s.call("bootstrap_annual", [0.04] * 5)
    expect.seq_close(got, [1.04 ** -t for t in range(1, 6)], tol=1e-12, what="bootstrap_annual([0.04] * 5)")


@check("Ten years, and the list left unchanged", concept="fi.bootstrapping",
       feedback="Work from the first maturity to the last, and build a new list rather than changing the one given.")
def longer(s):
    par = [0.021 + 0.001 * k for k in range(10)]
    expect.seq_close(s.call("bootstrap_annual", list(par)), ref(par), tol=1e-12, what="bootstrap_annual(ten par yields)")
    s.expect_no_mutation("bootstrap_annual", list(par))
