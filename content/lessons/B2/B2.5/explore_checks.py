import numpy as np

from qcheck import check, expect


@check("Euler's identity")
def e1(s):
    expect.close(float(s.var("euler")), float(s.var("sigma")(s.var("w"))), tol=1e-12, what="euler")


@check("A step funded pro rata")
def e2(s):
    w, analytic = s.var("w"), s.var("analytic")
    d = -w / (1 - w[0])
    d[0] = 1.0
    expect.close(float(s.var("along")), float((analytic * d).sum()), tol=1e-12, what="along")


@check("A cross partial with four points")
def e3(s):
    expect.close(float(s.var("cross")), 1_000.0, rel=1e-6, what="cross")


@check("Every fund, both ways of paying")
def e4(s):
    from_cash, pro_rata = np.asarray(s.var("from_cash"), dtype=float), np.asarray(s.var("pro_rata"), dtype=float)
    expect.true(from_cash.shape == (4,) and pro_rata.shape == (4,), "`from_cash` and `pro_rata` should each hold one rate per fund")
    expect.true(int(np.argmax(from_cash)) == 1 and int(np.argmax(pro_rata)) == 0,
                "`from_cash[i]` should be `analytic[i]`, and `pro_rata[i]` the directional derivative when fund i is bought by selling the others in proportion")
