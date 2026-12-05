import numpy as np
import pandas as pd

from qcheck import check, expect

_F = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")
_mom = _F["MOM"].dropna()
_q = _F["QUAL"].dropna()
_r12 = ((1 + _q).rolling(12).apply(np.prod, raw=True) - 1).dropna()
_d = _F[["QUAL", "MKT_RF", "SMB", "HML"]].dropna()
_X = np.column_stack([np.ones(len(_d)), _d[["MKT_RF", "SMB", "HML"]].to_numpy()])
_coef = np.linalg.lstsq(_X, _d["QUAL"].to_numpy(), rcond=None)[0]


@check("mom_positive_share computed")
def e1(s):
    expect.close(s.var("mom_positive_share"), (_mom > 0).mean(), tol=1e-9, what="mom_positive_share")


@check("qual_smb and qual_alpha computed")
def e2(s):
    expect.close(s.var("qual_smb"), _coef[2], tol=1e-6, what="qual_smb")
    expect.close(s.var("qual_alpha"), 12 * _coef[0], tol=1e-6, what="qual_alpha")


@check("qual_worst_12m computed")
def e3(s):
    expect.close(s.var("qual_worst_12m"), _r12.min(), tol=1e-9, what="qual_worst_12m")


@check("qual_losing_share computed")
def e4(s):
    expect.close(s.var("qual_losing_share"), (_r12 < 0).mean(), tol=1e-9, what="qual_losing_share")
