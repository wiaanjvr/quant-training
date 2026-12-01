import matplotlib.pyplot as plt
import numpy as np

from qcheck import check, expect


@check("Halving the step: forward halves, central quarters")
def e1(s):
    expect.close(float(s.var("fwd_ratio")), 2.0, tol=0.1, what="fwd_ratio")
    expect.close(float(s.var("cen_ratio")), 4.0, tol=0.2, what="cen_ratio")


@check("A tiny step drowned in rounding")
def e2(s):
    forward_error, central_error = s.var("tiny_errors")
    expect.true(forward_error > 1.0 and central_error > 0.1,
                "set `tiny_errors = errors(1e-13)` and print it")


@check("The V on log-log axes")
def e3(s):
    axes = [ax for number in plt.get_fignums() for ax in plt.figure(number).axes]
    expect.true(any(ax.get_xscale() == "log" and ax.get_yscale() == "log" and len(ax.lines) >= 2 for ax in axes),
                "plot both errors against `steps`, with `ax.set_xscale(\"log\")` and `ax.set_yscale(\"log\")`")


@check("A discount rate close to terminal growth")
def e4(s):
    rate = float(s.var("rate"))
    expect.true(0.025 < rate <= 0.03, "set `rate = 0.03` and run again")
