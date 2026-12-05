import math

import numpy as np
from scipy import stats

from qcheck import check, expect


def reference(values, vols, rho, c, h):
    """Matrix form: z sqrt(v' Sigma v) sqrt(h), with Sigma the daily covariance of returns."""
    s = np.array(vols) / math.sqrt(252)
    cov = np.array([[s[0] ** 2, rho * s[0] * s[1]], [rho * s[0] * s[1], s[1] ** 2]])
    v = np.array(values, dtype=float)
    return stats.norm.ppf(c) * math.sqrt(v @ cov @ v) * math.sqrt(h)


@check("The client's 1-day and 10-day 99% VaR", concept="risk.parametric_var",
       feedback="Use daily volatilities (annual / sqrt(252)), combine the two money amounts with the correlation, then z at 99% "
       "times the daily standard deviation times sqrt(horizon).")
def client(s):
    for h in (1, 10):
        expect.close(s.call("two_fund_var", (3_000_000, 2_000_000), (0.16, 0.06), -0.20, 0.99, h),
                     reference((3e6, 2e6), (0.16, 0.06), -0.20, 0.99, h), rel=1e-9,
                     what=f"two_fund_var((3_000_000, 2_000_000), (0.16, 0.06), -0.20, 0.99, {h})")


@check("Perfect correlation adds the two VaRs", category="edge", concept="risk.var_scaling",
       feedback="With a correlation of +1 the funds move as one, so the portfolio's VaR is the sum of their own; with -1 it "
       "is the difference.")
def extremes(s):
    alone = [reference((v, 0), (vol, 0.0), 0.0, 0.95, 1) for v, vol in ((3e6, 0.16), (2e6, 0.06))]
    expect.close(s.call("two_fund_var", (3_000_000, 2_000_000), (0.16, 0.06), 1.0, 0.95, 1), sum(alone), rel=1e-9,
                 what="two_fund_var(..., correlation=1.0, 0.95, 1)")
    expect.close(s.call("two_fund_var", (3_000_000, 2_000_000), (0.16, 0.06), -1.0, 0.95, 1), abs(alone[0] - alone[1]),
                 rel=1e-9, what="two_fund_var(..., correlation=-1.0, 0.95, 1)")


@check("Another confidence and horizon", concept="risk.parametric_var",
       feedback="The confidence sets z (1.645 at 95%, 2.326 at 99%) and the horizon enters as its square root.")
def other(s):
    expect.close(s.call("two_fund_var", (1_500_000, 4_000_000), (0.22, 0.05), 0.30, 0.95, 21),
                 reference((1.5e6, 4e6), (0.22, 0.05), 0.30, 0.95, 21), rel=1e-9,
                 what="two_fund_var((1_500_000, 4_000_000), (0.22, 0.05), 0.30, 0.95, 21)")
