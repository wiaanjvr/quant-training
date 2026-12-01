import numpy as np
from scipy import stats

from qcheck import check, expect


def own_payoff(s, r):
    r = np.asarray(r, dtype=float)
    return s.var("coupon") + np.where(r >= s.var("barrier"), 100.0, 100 * r)


@check("payoff_at_average: the payoff at E[R]")
def e1(s):
    rel, p = np.asarray(s.var("relatives")), np.asarray(s.var("probs"))
    expect.close(s.var("payoff_at_average"), float(own_payoff(s, (rel * p).sum())), tol=1e-9, what="payoff_at_average")


@check("barrier raised to 0.80")
def e2(s):
    expect.close(s.var("barrier"), 0.80, tol=1e-12, what="barrier")


@check("simulated_mean from 200,000 lognormal relatives")
def e3(s):
    m, sd, k, c = 0.06, 0.30, s.var("barrier"), s.var("coupon")
    below = stats.norm.cdf((np.log(k) - m) / sd)
    partial = np.exp(m + sd**2 / 2) * stats.norm.cdf((np.log(k) - m - sd**2) / sd)
    truth = c + 100 * ((1 - below) + partial)
    expect.estimate(s.var("simulated_mean"), truth, 11.0 / np.sqrt(200_000), z=5, what="simulated_mean")


@check("p_loss under the five scenarios")
def e4(s):
    rel, p = np.asarray(s.var("relatives")), np.asarray(s.var("probs"))
    expect.close(s.var("p_loss"), float(p[own_payoff(s, rel) < 100].sum()), tol=1e-9, what="p_loss")
