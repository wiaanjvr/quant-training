import numpy as np

from qcheck import check, expect


def _array(s, name):
    value = s.var(name)
    expect.true(isinstance(value, np.ndarray), f"`{name}` should be a NumPy array")
    return value


@check("the growth of 100 was computed on the whole array and timed")
def e1(s):
    growth = _array(s, "growth")
    reference = _array(s, "loop_growth")
    expect.true(growth.shape == reference.shape, "`growth` should have the same shape as `loop_growth`")
    expect.true(bool(np.allclose(growth, reference)), "`growth` should be `100 * closes / closes[0]`")
    seconds = s.var("vector_seconds")
    expect.true(isinstance(seconds, float) and seconds >= 0, "time the expression into `vector_seconds`")


@check("a per-day array was refused against the matrix")
def e2(s):
    error = s.error or {}
    expect.true(
        error.get("type") == "ValueError" and "broadcast" in error.get("message", ""),
        "subtract `returns.mean(axis=1)` from `returns` and let NumPy complain",
    )


@check("the daily average was subtracted as a column")
def e3(s):
    relative = _array(s, "relative")
    expect.true(relative.shape == (782, 60), "`relative` should have the shape of `returns`")
    expect.true(bool(np.allclose(relative.mean(axis=1), 0.0)), "each row of `relative` should average to zero")


@check("two generators with the same seed drew the same numbers")
def e4(s):
    first, second, third = _array(s, "first"), _array(s, "second"), _array(s, "third")
    expect.true(first.shape == second.shape == third.shape, "draw the same number of values each time")
    expect.true(bool(np.array_equal(first, second)), "`first` and `second` should use the same seed")
    expect.true(not np.array_equal(first, third), "`third` should use a different seed")
