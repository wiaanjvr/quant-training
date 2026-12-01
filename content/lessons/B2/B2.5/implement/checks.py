import numpy as np

from qcheck import check, expect, short

FENWICK = [470.0, 505.0, 540.0, 570.0, 595.0]
A = np.array([[4.0, 1.5, -0.5], [1.5, 3.0, 0.25], [-0.5, 0.25, 2.0]])
B = np.array([0.3, -1.2, 0.8])
X3 = np.array([0.7, -0.4, 1.1])


def quadratic(x):
    return 0.5 * float(x @ A @ x) + float(B @ x)


def ref_value(rate, growth, flows):
    n = len(flows)
    return sum(f * (1 + rate) ** -(k + 1) for k, f in enumerate(flows)) + flows[-1] * (1 + growth) / (rate - growth) * (1 + rate) ** -n


def ref_gradient(rate, growth, flows):
    """Complex-step partial derivatives: exact, and independent of the rules."""
    t = 1e-30
    return np.array([ref_value(complex(rate, t), growth, flows).imag / t, ref_value(rate, complex(growth, t), flows).imag / t])


def analytic_gradient(rate, growth, flows):
    n = len(flows)
    d_rate = (-sum((k + 1) * f * (1 + rate) ** (-k - 2) for k, f in enumerate(flows))
              - flows[-1] * (1 + growth) * ((rate - growth) ** -2 * (1 + rate) ** -n + n * (rate - growth) ** -1 * (1 + rate) ** (-n - 1)))
    d_growth = flows[-1] * (1 + rate) ** (1 - n) / (rate - growth) ** 2
    return d_rate, d_growth


def ref_hessian(rate, growth, flows):
    """Complex step applied to the analytic gradient, one coordinate at a time."""
    t = 1e-30
    by_rate = [v.imag / t for v in analytic_gradient(complex(rate, t), growth, flows)]
    by_growth = [v.imag / t for v in analytic_gradient(rate, complex(growth, t), flows)]
    return np.array([[by_rate[0], by_rate[1]], [by_growth[0], by_growth[1]]])


def expect_array(actual, expected, what, **tolerance):
    expected = np.asarray(expected, dtype=float)
    expect.true(isinstance(actual, np.ndarray), f"`{what}` should return a NumPy array, but it returned {short(actual)}.")
    expect.true(actual.shape == expected.shape, f"`{what}` has shape {actual.shape}; it should have shape {expected.shape}.")
    for index in np.ndindex(expected.shape):
        expect.close(float(actual[index]), float(expected[index]), what=f"{what}{list(index)}", **tolerance)


@check(
    "gradient: exact for a quadratic, up to rounding",
    concept="calc.gradient",
    feedback="Move one coordinate at a time: for each i, evaluate f at x plus and minus h in position i only, and "
    "divide the difference by 2h. For a quadratic the central difference has no truncation error, so the result "
    "should match A x + b to many digits.",
)
def quadratic_gradient(s):
    expect_array(s.call("gradient", quadratic, X3, 1e-5), A @ X3 + B, "gradient(quadratic, x, 1e-5)", tol=1e-7)


@check(
    "gradient leaves the caller's array alone",
    category="quality",
    concept="ds.numpy_arrays",
    feedback="`x + step` makes a new array; `x[i] += h` changes the caller's. If you must modify an array, work on "
    "`x.copy()`.",
)
def untouched(s):
    x = X3.copy()
    s.fn("gradient")(quadratic, x, 1e-5)
    expect.true(np.array_equal(x, X3), "`gradient(f, x, h)` changed the array `x` it was given.")


@check(
    "hessian: exact for a quadratic, and symmetric",
    concept="calc.hessian",
    feedback="The diagonal is the second difference (f(x + h e_i) - 2 f(x) + f(x - h e_i)) / h squared; each "
    "off-diagonal entry is the four-point formula, divided by 4 h squared. A quadratic's Hessian is the constant "
    "matrix A, and every Hessian of a smooth function is symmetric.",
)
def quadratic_hessian(s):
    got = s.call("hessian", quadratic, X3, 1e-4)
    expect_array(got, A, "hessian(quadratic, x, 1e-4)", tol=1e-5)
    expect.true(np.allclose(got, got.T, rtol=0, atol=1e-9), "`hessian(quadratic, x, 1e-4)` is not symmetric.")


@check(
    "hessian finds a pure cross partial",
    category="edge",
    concept="calc.hessian",
    feedback="For f(x) = x0 x1 the diagonal is zero and the cross partial is exactly 1. If your off-diagonal entries "
    "are zero, or half what they should be, look at the four points and the 4 h squared.",
)
def cross_only(s):
    got = s.call("hessian", lambda x: float(x[0] * x[1]), np.array([2.0, -3.0]), 1e-3)
    expect_array(got, [[0.0, 1.0], [1.0, 0.0]], "hessian(lambda x: x[0] * x[1], [2, -3], 1e-3)", tol=1e-6)


@check(
    "valuation: Fenwick Medical with x = [rate, growth]",
    concept="calc.partial_derivatives",
    feedback="The same valuation as B2.2, taking both assumptions from the vector x: x[0] is the discount rate and "
    "x[1] the terminal growth rate.",
)
def value(s):
    expect.close(s.call("valuation", np.array([0.075, 0.025]), FENWICK), ref_value(0.075, 0.025, FENWICK), kind="closed_form",
                 what="valuation([0.075, 0.025], FENWICK)")
    expect.raises(ValueError, s.fn("valuation"), np.array([0.03, 0.03]), FENWICK, what="valuation([0.03, 0.03], FENWICK)")


@check(
    "valuation_gradient: both partial derivatives, exactly",
    concept="calc.partial_derivatives",
    feedback="The rate partial is B2.2's slope. Only the terminal term involves g: the derivative of (1 + g) / "
    "(r - g) in g is (1 + r) / (r - g) squared by the quotient rule, times FCFF_N (1 + r) to the -N.",
)
def exact_gradient(s):
    for rate, growth, flows in [(0.075, 0.025, FENWICK), (0.11, 0.04, [80.0, 95.0, 120.0])]:
        expect_array(s.call("valuation_gradient", np.array([rate, growth]), flows), ref_gradient(rate, growth, flows),
                     f"valuation_gradient([{rate}, {growth}], ...)", kind="closed_form")


@check(
    "valuation_hessian: second partials and the cross partial, exactly",
    concept="calc.hessian",
    feedback="Differentiate each partial once more. The growth-growth entry is 2 FCFF_N (1 + r) to the 1 - N over "
    "(r - g) cubed. The cross partial differentiates dV/dg in r, a product of (1 + r) to the 1 - N and (r - g) to "
    "the -2. The rate-rate entry differentiates the rate slope again, term by term.",
)
def exact_hessian(s):
    for rate, growth, flows in [(0.075, 0.025, FENWICK), (0.11, 0.04, [80.0, 95.0, 120.0])]:
        got = s.call("valuation_hessian", np.array([rate, growth]), flows)
        expect_array(got, ref_hessian(rate, growth, flows), f"valuation_hessian([{rate}, {growth}], ...)", kind="closed_form")


@check(
    "Exact and finite-difference derivatives of the valuation agree",
    category="numerical",
    concept="calc.numerical_diff",
    feedback="With h = 1e-6 your gradient of your valuation should match your exact gradient to about one part in a "
    "million, and with h = 1e-4 your finite-difference Hessian should match the exact one to about one part in "
    "ten thousand. A disagreement means one of the four functions is wrong.",
)
def agree(s):
    x = np.array([0.075, 0.025])
    value_fn = lambda v: s.fn("valuation")(v, FENWICK)
    numeric = s.fn("gradient")(value_fn, x, 1e-6)
    exact = s.call("valuation_gradient", x, FENWICK)
    expect_array(numeric, exact, "gradient(valuation, x, 1e-6) against valuation_gradient", rel=1e-6)
    numeric_h = s.fn("hessian")(value_fn, x, 1e-4)
    exact_h = s.call("valuation_hessian", x, FENWICK)
    expect_array(numeric_h, exact_h, "hessian(valuation, x, 1e-4) against valuation_hessian", rel=1e-4)
