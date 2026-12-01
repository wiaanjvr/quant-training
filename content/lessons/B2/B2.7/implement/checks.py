import math

import numpy as np

from qcheck import check, expect, short

X5 = np.array([-2.0, -1.0, 0.0, 1.0, 2.0])
Y5 = np.array([5.38, 5.48, 5.55, 5.68, 5.75])
ELONGATED = lambda w: np.array([2 * w[0], 20 * w[1]])


def ref_descent(grad, x0, lr, tol, max_steps, beta=0.0):
    x, v = np.array(x0, dtype=float), np.zeros(len(x0))
    for steps in range(max_steps + 1):
        g = grad(x)
        if np.linalg.norm(g) <= tol:
            return x, steps, True
        if steps == max_steps:
            return x, steps, False
        v = beta * v + g
        x = x - lr * v
        if not np.all(np.isfinite(x)):
            return x, steps + 1, False


def run(s, label, *args, **kwargs):
    got = s.call("gradient_descent", *args, **kwargs)
    expect.true(isinstance(got, tuple) and len(got) == 3, f"`gradient_descent` should return (x, steps, converged), but it returned {short(got)}.")
    x, steps, converged = got
    expect.true(isinstance(x, np.ndarray), f"`gradient_descent` should return x as a NumPy array, but it is {short(x)}.")
    return x, steps, converged, label


@check(
    "Plain descent on 2x^2: the path and the stopping step",
    concept="calc.gradient_descent",
    feedback="Each step is x = x - learning_rate * grad(x), so on f(x) = 2x^2 with rate 0.1 the iterate is 0.6^k. Test the "
    "gradient before each step: stop, converged, as soon as its norm is at most tol. Count updates, not evaluations.",
)
def plain(s):
    grad = lambda x: 4 * x
    want_x, want_steps, _ = ref_descent(grad, [1.0], 0.1, 1e-6, 1000)
    x, steps, converged, label = run(s, "gradient_descent(grad, [1.0], 0.1, 1e-6, 1000)", grad, np.array([1.0]), 0.1, 1e-6, 1000)
    expect.equal(steps, want_steps, what=f"{label}[1]")
    expect.true(converged is True or converged == True, f"`{label}[2]` should be True: the gradient fell below tol.")
    expect.close(float(x[0]), 0.6**want_steps, kind="closed_form", what=f"{label}[0][0]")


@check(
    "An oscillating rate still converges; a starting point at the minimum takes no steps",
    category="edge",
    concept="calc.learning_rate",
    feedback="With rate 0.4, 1 - 0.4 x 4 = -0.6: the iterates alternate in sign and still shrink. When the gradient at x0 "
    "is already within tol, return x0 after zero steps.",
)
def oscillating(s):
    grad = lambda x: 4 * x
    want_x, want_steps, _ = ref_descent(grad, [1.0], 0.4, 1e-6, 1000)
    x, steps, converged, label = run(s, "gradient_descent(grad, [1.0], 0.4, 1e-6, 1000)", grad, np.array([1.0]), 0.4, 1e-6, 1000)
    expect.equal(steps, want_steps, what=f"{label}[1]")
    expect.close(float(x[0]), (-0.6) ** want_steps, kind="closed_form", what=f"{label}[0][0]")
    x, steps, converged, label = run(s, "gradient_descent(grad, [0.0], 0.1, 1e-6, 1000)", grad, np.array([0.0]), 0.1, 1e-6, 1000)
    expect.equal((steps, bool(converged)), (0, True), what=f"{label}[1:]")


@check(
    "Past the stability limit: not converged, and an overflow stops at once",
    concept="calc.learning_rate",
    feedback="Above 2/a = 0.5 each step overshoots further. When the step budget runs out, report converged False and "
    "steps == max_steps. When x stops being finite, stop immediately and report converged False, rather than "
    "carrying on with infinities.",
)
def diverging(s):
    grad = lambda x: 4 * x
    x, steps, converged, label = run(s, "gradient_descent(grad, [1.0], 0.6, 1e-6, 50)", grad, np.array([1.0]), 0.6, 1e-6, 50)
    expect.equal((steps, bool(converged)), (50, False), what=f"{label}[1:]")
    expect.close(float(x[0]), (-1.4) ** 50, kind="closed_form", what=f"{label}[0][0]")
    with np.errstate(over="ignore", invalid="ignore"):
        want = ref_descent(grad, [1.0], 1e6, 1e-6, 10_000)
        x, steps, converged, label = run(s, "gradient_descent(grad, [1.0], 1e6, 1e-6, 10_000)", grad, np.array([1.0]), 1e6, 1e-6, 10_000)
    expect.equal((steps, bool(converged)), (want[1], False), what=f"{label}[1:]")


@check(
    "Momentum: every iterate follows the rule",
    concept="calc.momentum_sgd",
    feedback="Keep a velocity that starts at zero: v = momentum * v + grad(x), then x = x - learning_rate * v. On the "
    "elongated bowl with tol = 0 the routine runs all 37 steps; its final point is compared with the rule to many digits.",
)
def momentum(s):
    want_x, _, _ = ref_descent(ELONGATED, [-3.0, 1.2], 0.02, 0.0, 37, beta=0.9)
    x, steps, converged, label = run(s, "gradient_descent(elongated, [-3.0, 1.2], 0.02, 0.0, 37, momentum=0.9)", ELONGATED, np.array([-3.0, 1.2]), 0.02, 0.0, 37, momentum=0.9)
    expect.equal(steps, 37, what=f"{label}[1]")
    for i in range(2):
        expect.close(float(x[i]), float(want_x[i]), kind="closed_form", what=f"{label}[0][{i}]")


@check(
    "Momentum converges where plain descent crawls",
    category="numerical",
    concept="calc.momentum_sgd",
    feedback="At rate 0.005 on the elongated bowl, plain descent needs about 1,550 steps to bring the gradient below 1e-6 "
    "and momentum 0.9 about 300. If your counts differ, compare your update with the rule step by step.",
)
def faster(s):
    _, plain_steps, _, _ = run(s, "", ELONGATED, np.array([-3.0, 1.2]), 0.005, 1e-6, 5000)
    _, heavy_steps, _, _ = run(s, "", ELONGATED, np.array([-3.0, 1.2]), 0.005, 1e-6, 5000, momentum=0.9)
    expect.equal((plain_steps, heavy_steps), (ref_descent(ELONGATED, [-3.0, 1.2], 0.005, 1e-6, 5000)[1],
                                              ref_descent(ELONGATED, [-3.0, 1.2], 0.005, 1e-6, 5000, beta=0.9)[1]),
                 what="(steps without momentum, steps with momentum 0.9)")


@check(
    "gradient_descent leaves x0 alone",
    category="quality",
    concept="py.loops",
    feedback="Work on a copy: `np.array(x0, dtype=float)` makes one. `x -= ...` on the caller's array changes their data.",
)
def untouched(s):
    x0 = np.array([-3.0, 1.2])
    s.fn("gradient_descent")(ELONGATED, x0, 0.05, 1e-6, 100)
    expect.true(np.array_equal(x0, [-3.0, 1.2]), "`gradient_descent` changed the `x0` array it was given.")


@check(
    "line_loss, line_gradient and least_squares_line",
    concept="calc.gradient",
    feedback="The loss is the mean of the squared residuals a + b x - y. Its gradient is (2 mean(r), 2 mean(r x)). The "
    "closed form: slope = sum((x - mean x)(y - mean y)) / sum((x - mean x)^2), intercept = mean y - slope mean x.",
)
def line(s):
    params = np.array([0.4, 1.3])
    r = params[0] + params[1] * X5 - Y5
    expect.close(s.call("line_loss", params, X5, Y5), float((r**2).mean()), kind="closed_form", what="line_loss([0.4, 1.3], x, y)")
    t = 1e-30
    want = [sum((complex(0.4, t * (i == 0)) + complex(1.3, t * (i == 1)) * xi - yi) ** 2 for xi, yi in zip(X5, Y5)).imag / t / 5 for i in range(2)]
    got = s.call("line_gradient", params, X5, Y5)
    expect.true(isinstance(got, np.ndarray) and got.shape == (2,), f"`line_gradient` should return an array of shape (2,), but it returned {short(got)}.")
    for i in range(2):
        expect.close(float(got[i]), want[i], kind="closed_form", what=f"line_gradient([0.4, 1.3], x, y)[{i}]")
    slope, intercept = np.polyfit(X5 + 2023, Y5, 1)
    got = s.call("least_squares_line", X5 + 2023, Y5)
    expect.close(float(got[0]), intercept, rel=1e-9, what="least_squares_line(years, y)[0]")
    expect.close(float(got[1]), slope, rel=1e-9, what="least_squares_line(years, y)[1]")


@check(
    "Descent on centred x agrees with least squares",
    category="numerical",
    concept="calc.gradient_descent",
    feedback="Run your gradient_descent on your line_gradient with centred x, a rate of 0.25 and tol 1e-12. It must "
    "converge, to the least-squares line within about one part in a million. If it does not, one of the two functions "
    "disagrees with the other.",
)
def agrees(s):
    grad = lambda p: s.fn("line_gradient")(p, X5, Y5)
    x, steps, converged = s.fn("gradient_descent")(grad, np.zeros(2), 0.25, 1e-12, 1000)
    expect.true(bool(converged), f"Descent on the centred line fit did not converge in 1,000 steps (it stopped after {steps}).")
    slope, intercept = np.polyfit(X5, Y5, 1)
    expect.close(float(x[0]), intercept, kind="numerical", what="the descent's intercept")
    expect.close(float(x[1]), slope, kind="numerical", what="the descent's slope")
