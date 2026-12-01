import numpy as np

from qcheck import check, expect


def reference_pv(flows, rate):
    """Independent route: discount factors built by repeated division, then a dot product."""
    factors = []
    factor = 1.0
    for _ in flows:
        factor /= 1 + rate
        factors.append(factor)
    return float(np.dot(np.array(flows, dtype=float), np.array(factors)))


def gordon_closed_form(d0, r, g):
    return d0 * (1 + g) / (r - g)


@check(
    "present_value: three payments of 100 at 10% are worth 248.69",
    concept="val.present_value",
    feedback="Each cash flow is divided by (1 + rate) raised to its own year, and the first item in the list is "
    "year 1, not year 0. If your answer is 273.55, the first payment was not discounted at all.",
)
def pv_basic(s):
    s.expect_call("present_value", [100.0, 100.0, 100.0], 0.10, returns=reference_pv([100, 100, 100], 0.10), rel=1e-9)


@check(
    "present_value: a payment in year 2 only is discounted twice",
    concept="val.present_value",
    feedback="The position of a cash flow in the list is its year. A zero in first place still occupies year 1.",
)
def pv_position(s):
    s.expect_call("present_value", [0.0, 121.0], 0.10, returns=100.0, rel=1e-9)


@check("present_value accepts a NumPy array and returns a float", category="edge", concept="ds.numpy_vectorisation")
def pv_array(s):
    flows = np.array([3.43, 3.53, 3.64])
    value = s.call("present_value", flows, 0.07)
    expect.is_type(value, float, what="present_value(np.array([3.43, 3.53, 3.64]), 0.07)")
    expect.close(value, reference_pv([3.43, 3.53, 3.64], 0.07), kind="closed_form",
                 what="present_value(np.array([3.43, 3.53, 3.64]), 0.07)")


@check("present_value at a zero rate is the plain sum", category="edge", concept="fin.time_value")
def pv_zero_rate(s):
    s.expect_call("present_value", [10.0, 20.0, 30.0, 40.0], 0.0, returns=100.0, rel=1e-12)


@check(
    "present_value is vectorised",
    category="efficiency",
    concept="ds.numpy_vectorisation",
    feedback="Build an array of years with `np.arange` and let NumPy divide every cash flow at once. A `for` loop "
    "or a comprehension inside `present_value` is what the brief asked you to avoid.",
)
def pv_vectorised(s):
    s.fn("present_value")
    expect.true(
        not s.uses_loop(within="present_value") and not s.uses_comprehension(within="present_value"),
        "`present_value` contains a loop or a comprehension. Use NumPy arrays instead.",
    )


@check(
    "gordon_value: Eastmere Water at 7% with 3% growth is 85.70",
    concept="val.gordon_growth",
    feedback="The numerator is next year's dividend, last_dividend x (1 + growth), not the dividend already paid. "
    "Dividing the last dividend by r - g undervalues the share by the factor (1 + g).",
)
def gordon_emw(s):
    s.expect_call("gordon_value", 3.3283, 0.07, 0.03, returns=gordon_closed_form(3.3283, 0.07, 0.03), rel=1e-9)


@check("gordon_value with no growth is a perpetuity, D / r", category="edge", concept="val.gordon_growth")
def gordon_flat(s):
    s.expect_call("gordon_value", 2.5, 0.08, 0.0, returns=31.25, rel=1e-9)


@check(
    "gordon_value refuses growth at or above the required return",
    category="edge",
    concept="val.gordon_growth",
    feedback="When growth is not below the required return, every discounted dividend is at least as large as the "
    "last and the sum is infinite. Check the inputs before dividing, and raise ValueError.",
)
def gordon_guard(s):
    fn = s.fn("gordon_value")
    expect.raises(ValueError, fn, 3.3283, 0.07, 0.07, what="gordon_value(3.3283, 0.07, 0.07)")
    expect.raises(ValueError, fn, 3.3283, 0.07, 0.09, what="gordon_value(3.3283, 0.07, 0.09)")


@check(
    "A very long stream of growing dividends approaches the Gordon value",
    category="numerical",
    concept="val.gordon_growth",
    feedback="Your two functions disagree about the same stream. The Gordon formula is the sum of every "
    "discounted dividend from year 1 onwards, each one (1 + g) times the last.",
)
def gordon_is_the_limit(s):
    years = np.arange(1, 3001)
    for d0, r, g in [(3.3283, 0.07, 0.03), (17.7946, 0.1165, 0.05)]:
        stream = d0 * (1 + g) ** years
        long_sum = s.call("present_value", stream, r)
        closed = s.call("gordon_value", d0, r, g)
        expect.close(long_sum, closed, rel=1e-9,
                     what=f"present_value(3,000 years of {d0} growing at {g}) against gordon_value({d0}, {r}, {g})")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="val.gordon_growth",
    feedback="A hidden case values a dividend that shrinks every year. Negative growth is below any positive "
    "required return, so the formula still applies; nothing about it needs special treatment.",
)
def gordon_decline(s):
    s.expect_call("gordon_value", 7.1448, 0.10, -0.02, returns=gordon_closed_form(7.1448, 0.10, -0.02), rel=1e-9)
