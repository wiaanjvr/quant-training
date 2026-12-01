import numpy as np


def gradient_descent(grad, x0, learning_rate, tol, max_steps, momentum=0.0):
    """(x, steps, converged): gradient descent with optional momentum and an honest stopping rule.

    Each step: v = momentum * v + grad(x); x = x - learning_rate * v. Stops when the gradient's norm is at most
    tol (converged), when max_steps updates have been made, or as soon as x stops being finite (not converged)."""
    x = np.array(x0, dtype=float)
    v = np.zeros_like(x)
    steps = 0
    while True:
        g = grad(x)
        if np.linalg.norm(g) <= tol:
            return x, steps, True
        if steps == max_steps:
            return x, steps, False
        v = momentum * v + g
        x = x - learning_rate * v
        steps += 1
        if not np.all(np.isfinite(x)):
            return x, steps, False


def line_loss(params, x, y):
    """Mean squared error of the line a + b x through the points."""
    a, b = params
    return float(((a + b * x - y) ** 2).mean())


def line_gradient(params, x, y):
    """Exact gradient of line_loss: (2 mean(r), 2 mean(r x)) with residuals r = a + b x - y."""
    a, b = params
    residuals = a + b * x - y
    return np.array([2 * residuals.mean(), 2 * (residuals * x).mean()])


def least_squares_line(x, y):
    """(a, b) of the least-squares line: where line_gradient is zero."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    slope = ((x - x.mean()) * (y - y.mean())).sum() / ((x - x.mean()) ** 2).sum()
    return float(y.mean() - slope * x.mean()), float(slope)


# Try your functions here. Run executes this file; Submit assesses the functions.
print(gradient_descent(lambda x: 4 * x, np.array([1.0]), 0.1, 1e-6, 1000))
print(gradient_descent(lambda x: 4 * x, np.array([1.0]), 0.6, 1e-6, 50))
x = np.array([-2.0, -1.0, 0.0, 1.0, 2.0])
y = np.array([5.38, 5.48, 5.55, 5.68, 5.75])
fit, steps, ok = gradient_descent(lambda p: line_gradient(p, x, y), np.zeros(2), 0.25, 1e-12, 1000)
print(fit, steps, ok, least_squares_line(x, y))
