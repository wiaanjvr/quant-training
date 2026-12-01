import matplotlib.pyplot as plt
import numpy as np

from qcheck import check, expect


@check("The formula broken by a huge frequency")
def e1(s):
    expect.true(s.var("m_huge") >= 10**16, "set `m_huge = 10**17`")
    expect.close(float(s.var("naive_huge")), 1_000_000.0, tol=1e-6, what="naive_huge")


@check("The stable formula reaches the limit")
def e2(s):
    expect.close(float(s.var("stable_huge")), 1_000_000 * np.exp(0.4), rel=1e-12, what="stable_huge")


@check("A 0/0 provoked")
def e3(s):
    error = s.error
    expect.true(error is not None and error["type"] == "ZeroDivisionError", "call `plan(0.0)` and let it raise")


@check("Camille's picture on a log axis")
def e4(s):
    axes = [ax for number in plt.get_fignums() for ax in plt.figure(number).axes]
    expect.true(any(ax.get_xscale() == "log" and ax.lines for ax in axes),
                "plot the values on an axes and call `ax.set_xscale(\"log\")`")
