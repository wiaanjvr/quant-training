import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect

_level = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
_losses = -_level.pct_change().dropna()


@check("xi_975 computed")
def e1(s):
    u = np.quantile(_losses, 0.975)
    want = stats.genpareto.fit((_losses[_losses > u] - u).to_numpy(), floc=0)[0]
    expect.close(s.var("xi_975"), want, tol=2e-3, what="xi_975")


@check("scipy_c computed")
def e2(s):
    monthly = _losses.groupby(_losses.index.to_period("M")).max().to_numpy()
    expect.close(s.var("scipy_c"), stats.genextreme.fit(monthly)[0], tol=5e-3, what="scipy_c")


@check("normal_50y computed")
def e3(s):
    r = -_losses
    want = -(r.mean() + r.std(ddof=1) * stats.norm.ppf(1 / (50 * 252)))
    expect.close(s.var("normal_50y"), want, tol=2e-4, what="normal_50y")


@check("worst_drawdown computed")
def e4(s):
    want = float((_level / _level.cummax() - 1).min())
    expect.close(abs(float(s.var("worst_drawdown"))), abs(want), tol=1e-4, what="worst_drawdown")
