import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

from qcheck import check, expect


@check("p_t: the fitted t's tail probability")
def e1(s):
    returns = np.asarray(s.var("returns"), dtype=float)
    df, loc, scale = stats.t.fit(returns)
    expect.close(s.var("p_t"), stats.t.cdf(s.var("threshold"), df, loc, scale), rel=1e-4, what="p_t")


@check("threshold moved to -2%")
def e2(s):
    expect.close(s.var("threshold"), -0.02, tol=1e-9, what="threshold")


@check("A histogram with the normal pdf drawn over it")
def e3(s):
    axes = [ax for n in plt.get_fignums() for ax in plt.figure(n).axes]
    expect.true(any(ax.patches and ax.lines for ax in axes), "draw the histogram and the pdf on the same axes")


@check("simulated_count from the normal model")
def e4(s):
    count = s.var("simulated_count")
    expect.true(isinstance(count, (int, np.integer)) and count >= 0, "simulated_count should be a count of days")
