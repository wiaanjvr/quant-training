import math

import numpy as np

from qcheck import check, expect, short

SENS, VOLS, RHO, LOSS = (22_000_000.0, 18_000_000.0), (0.18, 0.12), 0.5, 10_000_000.0


def ref(s, v, rho, L):
    s = np.array(s)
    S = np.diag(v) @ np.array([[1, rho], [rho, 1]]) @ np.diag(v)
    q = s @ S @ s
    return -L * S @ s / q, L / math.sqrt(q)


@check("The family's most likely way to lose a quarter", concept="risk.reverse_stress",
       feedback="x* = -L S s / (s' S s) with S built from the two volatilities and the correlation; k = L / sqrt(s' S s).")
def family(s):
    got = s.call("most_likely_loss", SENS, VOLS, RHO, LOSS)
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`most_likely_loss(...)` should return (moves, k); it returned {short(got)}.")
    x, k = ref(SENS, VOLS, RHO, LOSS)
    expect.seq_close(list(got[0]), list(x), tol=1e-12, what="most_likely_loss(...)[0]")
    expect.close(float(got[1]), k, rel=1e-12, what="most_likely_loss(...)[1]")


@check("The moves lose exactly the loss", concept="risk.sensitivity_analysis",
       feedback="Under a linear P&L the loss is the sensitivities times the moves; the most likely moves sit exactly on it.")
def exact(s):
    moves, _ = s.call("most_likely_loss", SENS, VOLS, RHO, LOSS)
    expect.close(float(np.dot(SENS, moves)), -LOSS, rel=1e-12, what="sensitivities . moves")


@check("Correlation brings the loss closer", category="edge", concept="risk.reverse_stress",
       feedback="With both sensitivities positive, a higher correlation raises the P&L's standard deviation, so the same loss "
       "is fewer standard deviations away.")
def correlation(s):
    k_low = s.call("most_likely_loss", SENS, VOLS, 0.0, LOSS)[1]
    k_high = s.call("most_likely_loss", SENS, VOLS, 0.9, LOSS)[1]
    expect.close(float(k_high), ref(SENS, VOLS, 0.9, LOSS)[1], rel=1e-12, what="most_likely_loss(..., 0.9, ...)[1]")
    expect.true(k_high < k_low, "A higher correlation should give a smaller distance.")
