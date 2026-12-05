import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect

_p = pd.read_csv("prices.csv", parse_dates=["date"])
_sec = pd.read_csv("securities.csv").set_index("ticker")["sector"]
_r = _p.pivot(index="date", columns="ticker", values="close").pct_change().dropna()
_s = pd.DataFrame({n: _r[_sec.index[_sec == n]].mean(axis=1) for n in ("Financials", "Real Estate")})
_reg = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"].reindex(_s.index)
_u = _s.rank().to_numpy() / (len(_s) + 1)
_rho = np.sin(np.pi / 2 * stats.kendalltau(_s.iloc[:, 0], _s.iloc[:, 1])[0])


@check("crisis_corr computed")
def e1(s):
    expect.close(s.var("crisis_corr"), _s[_reg == "high_volatility"].corr().iloc[0, 1], tol=1e-6, what="crisis_corr")


@check("joint_days computed")
def e2(s):
    expect.equal(int(s.var("joint_days")), int(np.all(_u <= 0.05, axis=1).sum()), what="joint_days")


@check("gauss_days computed")
def e3(s):
    z = stats.norm.ppf(0.05)
    want = stats.multivariate_normal([0, 0], [[1, _rho], [_rho, 1]]).cdf([z, z]) * len(_s)
    expect.close(s.var("gauss_days"), want, tol=0.6, what="gauss_days")


@check("shared_joint and separate_joint computed")
def e4(s):
    shared, separate = float(s.var("shared_joint")), float(s.var("separate_joint"))
    expect.true(0.001 < shared < 0.004 and separate < 0.6 * shared,
                "shared_joint should be the share of simulated days with both uniforms at or below 0.01 using one chi-square per row; separate_joint the same with one per column.")
