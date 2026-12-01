import numpy as np
from scipy.optimize import brentq


def stationary_points(df, a, b, n):
    """Sorted roots of df in [a, b] where it changes sign, located with brentq on n equal sub-intervals."""
    grid = np.linspace(a, b, n + 1)
    values = [df(x) for x in grid]
    roots = []
    for i in range(n):
        if values[i] * values[i + 1] < 0:
            roots.append(float(brentq(df, grid[i], grid[i + 1])))
    return roots


def classify(curvature, tol=1e-9):
    """'minimum', 'maximum', 'saddle' or 'inconclusive' from a second derivative or a Hessian.

    The eigenvalues of a symmetric matrix are its extreme curvatures; a number is a 1 x 1 matrix."""
    eigenvalues = np.linalg.eigvalsh(np.atleast_2d(np.asarray(curvature, dtype=float)))
    up = int((eigenvalues > tol).sum())
    down = int((eigenvalues < -tol).sum())
    if up == len(eigenvalues):
        return "minimum"
    if down == len(eigenvalues):
        return "maximum"
    if up > 0 and down > 0:
        return "saddle"
    return "inconclusive"


def best_on_interval(f, df, a, b, n, goal):
    """(x, f(x)) for the smallest ('min') or largest ('max') value of f on [a, b].

    On a closed interval the global optimum is at a stationary point or at an end: compare them all."""
    if goal not in ("min", "max"):
        raise ValueError("goal must be 'min' or 'max'")
    candidates = [float(a), *stationary_points(df, a, b, n), float(b)]
    pick = min if goal == "min" else max
    best = pick(candidates, key=f)
    return best, f(best)


# Try your functions here. Run executes this file; Submit assesses the functions.
f = lambda x: 3 * x**4 - 4 * x**3 - 12 * x**2 + 5
df = lambda x: 12 * x**3 - 12 * x**2 - 24 * x
d2f = lambda x: 36 * x**2 - 24 * x - 24
for x in stationary_points(df, -2.13, 3.07, 1000):
    print(f"x = {x:+.6f}: {classify(d2f(x))}, f = {f(x):.4f}")
print("min", best_on_interval(f, df, -2.13, 3.07, 1000, "min"))
print("max", best_on_interval(f, df, -2.13, 3.07, 1000, "max"))
print(classify(np.array([[2.0, 3.0], [3.0, 2.0]])))
