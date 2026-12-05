import json

import numpy as np

from qcheck import check, expect

_m = json.load(open("manifest.json"))["transition_matrix"]
_P = np.array(_m["daily"])
_A = np.vstack([_P.T - np.eye(4), np.ones(4)])
PI = np.linalg.lstsq(_A, np.r_[np.zeros(4), 1.0], rcond=None)[0]
_u = np.array([0.0, 0.0, 0.0, 1.0])
for _ in range(100):
    _u = _u @ _P
GAP = float(np.abs(_u - PI).max())


@check("pi_true computed")
def e1(s):
    got = np.asarray(s.var("pi_true"), dtype=float).ravel()
    expect.true(got.shape == (4,) and np.allclose(got, PI, atol=1e-6), "pi_true should be the stationary distribution of P_true.")


@check("gap_100 computed")
def e2(s):
    expect.close(s.var("gap_100"), GAP, tol=1e-6, what="gap_100")


@check("spells_true computed")
def e3(s):
    got = np.asarray(s.var("spells_true"), dtype=float).ravel()
    expect.true(got.shape == (4,) and np.allclose(got, 1 / (1 - np.diag(_P)), rtol=1e-6), "spells_true should be 1 / (1 - p_ii) for each regime.")


@check("pi_sim computed")
def e4(s):
    got = np.asarray(s.var("pi_sim"), dtype=float).ravel()
    expect.true(got.shape == (4,) and (np.isnan(got).any() or (abs(got.sum() - 1) < 1e-6 and (got > -1e-9).all())),
                "pi_sim should be the stationary distribution of a matrix estimated from a simulated path.")
