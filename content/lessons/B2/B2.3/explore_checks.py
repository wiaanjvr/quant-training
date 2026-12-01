import matplotlib.pyplot as plt

from qcheck import check, expect


@check("Half the shock")
def e1(s):
    expect.close(float(s.var("shock")), 0.005, tol=1e-12, what="shock")


@check("A large fall in yields")
def e2(s):
    expect.true(float(s.var("shock")) <= -0.03 + 1e-12, "set `shock = -0.03` and run again")


@check("A second difference drowned in rounding")
def e3(s):
    tiny, exact = float(s.var("curv_tiny")), float(s.var("curvature")(s.var("y0")))
    expect.true(abs(tiny - exact) > 0.01 * abs(exact), "set `curv_tiny = second_difference(price, y0, 1e-9)`")


@check("Repricing and both approximations on one chart")
def e4(s):
    axes = [ax for number in plt.get_fignums() for ax in plt.figure(number).axes]
    expect.true(any(len(ax.lines) >= 3 for ax in axes), "plot the repriced change and both approximations on one axes")
