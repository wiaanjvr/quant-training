import numpy as np


def gradient_descent(grad, x0, learning_rate, tol, max_steps, momentum=0.0):
    """(x, steps, converged): gradient descent with optional momentum and an honest stopping rule."""
    ...


def line_loss(params, x, y):
    """Mean squared error of the line a + b x through the points."""
    ...


def line_gradient(params, x, y):
    """Exact gradient of line_loss with respect to [a, b]."""
    ...


def least_squares_line(x, y):
    """(a, b) of the least-squares line, from the closed form."""
    ...


# Try your functions here. Run executes this file; Submit assesses the functions.
print(gradient_descent(lambda x: 4 * x, np.array([1.0]), 0.1, 1e-6, 1000))
