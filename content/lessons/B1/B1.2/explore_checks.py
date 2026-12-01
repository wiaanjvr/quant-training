import numpy as np

from qcheck import check, expect


@check("Both orders of the product computed")
def e1(s):
    SK, KS = s.var("SK"), s.var("KS")
    shear, scale = s.var("shear"), s.var("scale")
    expect.true(
        isinstance(SK, np.ndarray) and isinstance(KS, np.ndarray)
        and np.allclose(SK, shear @ scale) and np.allclose(KS, scale @ shear),
        "`SK` should be `shear @ scale` and `KS` should be `scale @ shear`.",
    )


@check("A product is one map after another")
def e2(s):
    step, once = s.var("step_by_step"), s.var("at_once")
    shear, scale, v = s.var("shear"), s.var("scale"), s.var("v")
    expect.true(
        np.allclose(step, scale @ (shear @ v)) and np.allclose(once, (scale @ shear) @ v),
        "`step_by_step` should be `scale @ (shear @ v)` and `at_once` should be `(scale @ shear) @ v`.",
    )


@check("The wrong-way-round product refused")
def e3(s):
    error = s.error
    expect.true(
        error is not None and error["type"] == "ValueError" and "72" in error["message"],
        "Run `X @ W` and let it raise.",
    )


@check("Every account on every day")
def e4(s):
    history = s.var("history")
    X, W = s.var("X"), s.var("W")
    expect.true(
        isinstance(history, np.ndarray) and history.shape == (X.shape[0], W.shape[0]) and np.allclose(history, X @ W.T),
        "`history` should be `X @ W.T`, shape (782, 72).",
    )
