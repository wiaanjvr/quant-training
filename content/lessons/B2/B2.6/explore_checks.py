import numpy as np

from qcheck import check, expect


@check("A family that values today's spending more")
def e1(s):
    expect.true(abs(float(s.var("trade_off")) - 4.5) < 1e-12, "Set `trade_off = 4.5` and run again.")


@check("Maximise the chance alone")
def e2(s):
    expect.true(float(s.var("trade_off")) == 0.0, "Set `trade_off = 0` and run again.")


@check("An optimiser with no domain")
def e3(s):
    res = s.var("res_free")
    expect.true(float(np.asarray(res.x)[0]) < 0, "`res_free` should be the result of `minimize` on `-objective`, started at 0.05.")


@check("Started at a saddle")
def e4(s):
    res = s.var("res_saddle")
    x = np.asarray(res.x, dtype=float)
    expect.true(x.shape == (2,) and np.allclose(x, [-1.0, 0.0], atol=1e-4),
                "`res_saddle` should be `minimize` on g, started exactly at (-1, 0).")
