import numpy as np

from qcheck import check, expect


@check("Every account's return from one product")
def e1(s):
    day = s.var("day")
    W, r = s.var("W"), s.var("r")
    expect.true(isinstance(day, np.ndarray) and day.shape == (W.shape[0],), "`day` should be `W @ r`, shape (72,).")
    expect.true(np.allclose(day, W @ r), "`day` should be `W @ r`.")


@check("A half-and-half blend of two accounts")
def e2(s):
    blend = s.var("blend")
    W = s.var("W")
    expect.true(
        isinstance(blend, np.ndarray) and blend.shape == W[0].shape and np.allclose(blend, 0.5 * W[0] + 0.5 * W[1]),
        "`blend` should be `0.5 * W[0] + 0.5 * W[1]`.",
    )


@check("Effective number of holdings for every account")
def e3(s):
    effective = s.var("effective")
    W = s.var("W")
    expect.true(
        isinstance(effective, np.ndarray) and effective.shape == (W.shape[0],)
        and np.allclose(effective, 1 / (W**2).sum(axis=1)),
        "`effective` should be `1 / (W ** 2).sum(axis=1)`.",
    )


@check("A shape mismatch provoked")
def e4(s):
    error = s.error
    expect.true(
        error is not None and error["type"] == "ValueError" and "59" in error["message"],
        "Run `W @ r[:59]` and let it raise.",
    )
