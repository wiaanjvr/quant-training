import numpy as np
import pandas as pd

from qcheck import check, expect

_d = pd.read_csv("six_indices.csv").set_index("month")
_y = _d.pop("ashby_fund").to_numpy()
VIFS = np.diag(np.linalg.inv(np.corrcoef(_d.to_numpy().T)))


def _coef(y, F):
    X = np.column_stack([np.ones(len(y)), F])
    return np.linalg.solve(X.T @ X, X.T @ y)


_F = _d.drop(columns="universe").to_numpy()
MAX_CHANGE = np.abs(_coef(_y, _F)[1:] - _coef(_y[:33], _F[:33])[1:]).max()
_lv = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
_pair = pd.concat([_lv.shift(-21) / _lv - 1, _lv / _lv.shift(63) - 1], axis=1).dropna()
_X = np.column_stack([np.ones(len(_pair)), _pair.iloc[:, 1]])
_Y = _pair.iloc[:, 0].to_numpy()
_b = np.linalg.solve(_X.T @ _X, _X.T @ _Y)
_e = _Y - _X @ _b
RESID_AC = np.corrcoef(_e[1:], _e[:-1])[0, 1]
_inv = np.linalg.inv(_X.T @ _X)
T_CLASSICAL = _b[1] / np.sqrt(_e @ _e / (len(_Y) - 2) * _inv[1, 1])
_Xe = _X * _e[:, None]
_S = _Xe.T @ _Xe
for _l in range(1, 22):
    _G = _Xe[_l:].T @ _Xe[:-_l]
    _S = _S + (1 - _l / 22) * (_G + _G.T)
T_NW = _b[1] / np.sqrt((_inv @ _S @ _inv)[1, 1])


@check("vifs computed")
def e1(s):
    got = np.asarray(s.var("vifs"), dtype=float).ravel()
    expect.true(got.shape == (6,), "vifs should hold six values, one per index.")
    for a, b in zip(got, VIFS):
        expect.close(a, b, rel=1e-6, what="vifs")


@check("max_change computed")
def e2(s):
    expect.close(s.var("max_change"), MAX_CHANGE, tol=1e-6, what="max_change")


@check("resid_ac computed")
def e3(s):
    expect.close(s.var("resid_ac"), RESID_AC, tol=1e-4, what="resid_ac")


@check("t_classical and t_newey_west computed")
def e4(s):
    expect.close(s.var("t_classical"), T_CLASSICAL, tol=1e-3, what="t_classical")
    expect.close(s.var("t_newey_west"), T_NW, tol=0.02, what="t_newey_west")
