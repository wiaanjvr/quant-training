import numpy as np
from scipy import stats

from qcheck import check, expect

N65 = np.sqrt(65)
H30 = stats.norm.ppf(1 - 0.05 / 60)
# Monthly t-statistics of a mean with 64 degrees of freedom; noncentral when the premium is real.
LUCKY = 1 - (1 - 2 * stats.t.sf(1.96, 64)) ** 30
LUCKY_H = 1 - (1 - 2 * stats.t.sf(H30, 64)) ** 30
POWER = stats.nct.sf(1.96, 64, 0.02 / 0.05 * N65) + stats.nct.cdf(-1.96, 64, 0.02 / 0.05 * N65)
POWER_H = stats.nct.sf(H30, 64, 0.02 / 0.05 * N65)


@check("share_lucky computed")
def e1(s):
    expect.close(s.var("share_lucky"), LUCKY, tol=0.04, what="share_lucky")


@check("share_lucky_hurdle computed")
def e2(s):
    expect.close(s.var("share_lucky_hurdle"), LUCKY_H, tol=0.03, what="share_lucky_hurdle")


@check("power_65 computed")
def e3(s):
    expect.close(s.var("power_65"), POWER, tol=0.04, what="power_65")


@check("power_hurdle computed")
def e4(s):
    expect.close(s.var("power_hurdle"), POWER_H, tol=0.05, what="power_hurdle")
