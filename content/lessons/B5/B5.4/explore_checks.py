import numpy as np
import pandas as pd

from qcheck import check, expect

_t = pd.read_csv("review_table.csv")
_a, _s = _t["alpha"].to_numpy(), _t["alpha_se"].to_numpy()


def _marginal(tau):
    v = _s**2 + tau**2
    mu = np.sum(_a / v) / np.sum(1 / v)
    return mu, -0.5 * np.sum(np.log(2 * np.pi * v) + (_a - mu) ** 2 / v)


_grid = np.arange(0, 0.06 + 1e-12, 0.0001)
_prof = np.array([_marginal(t)[1] for t in _grid])
_tau = _grid[_prof.argmax()]
COMPLETE = np.sum(_a / _s**2) / np.sum(1 / _s**2)
DROP = _marginal(0.02)[1] - _prof.max()
_j = list(_t["manager"]).index("Shearwater Global Growth")
WEIGHT = _s[_j] ** 2 / (_s[_j] ** 2 + _tau**2)


@check("complete_pooling computed")
def e1(s):
    expect.close(s.var("complete_pooling"), COMPLETE, tol=1e-6, what="complete_pooling")


@check("profile_drop computed")
def e2(s):
    expect.close(s.var("profile_drop"), DROP, tol=1e-3, what="profile_drop")


@check("shearwater_weight computed")
def e3(s):
    expect.close(s.var("shearwater_weight"), WEIGHT, tol=2e-3, what="shearwater_weight")


@check("ppc_hits computed")
def e4(s):
    value = float(s.var("ppc_hits"))
    expect.true(0.002 < value < 0.012, f"ppc_hits is {value:.4f}; it should be the share of replicated years with at least 11 positive months.")
