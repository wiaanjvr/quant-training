import numpy as np

from qcheck import check, expect


def _array(s, name):
    value = s.var(name)
    expect.true(isinstance(value, np.ndarray), f"`{name}` should still be a NumPy array")
    return value


@check("a fractional share count was stored in an integer array")
def e1(s):
    shares = _array(s, "shares")
    expect.true(shares.dtype.kind == "i", "keep `shares` as the integer array the starter creates")
    expect.true(shares.size > 0 and shares[0] == 400, "set `shares[0] = 400.9` and print `shares`")


@check("writing into a slice changed the matrix it came from")
def e2(s):
    closes = _array(s, "closes")
    expect.true(closes.ndim == 2 and len(closes) >= 5, "`closes` should still be the price matrix")
    expect.true(bool(np.all(closes[:5] == 0)), "slice the first five rows into `first_week` and set `first_week[:] = 0`")


@check("aggregated along each axis")
def e3(s):
    per_ticker = _array(s, "per_ticker")
    per_day = _array(s, "per_day")
    expect.true(per_ticker.shape == (60,), "`per_ticker` should be `closes.mean(axis=0)`")
    expect.true(per_day.shape == (783,), "`per_day` should be `closes.mean(axis=1)`")


@check("reshape refused a feed with missing rows")
def e4(s):
    error = s.error or {}
    expect.true(
        error.get("type") == "ValueError" and "reshape" in error.get("message", ""),
        "read `prices_feed_with_gaps.csv` with the same code and let `reshape` complain",
    )
