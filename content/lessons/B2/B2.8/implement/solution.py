import numpy as np


def chord_gap(f, x, y, theta):
    """theta f(x) + (1 - theta) f(y) - f(theta x + (1 - theta) y): never negative for a convex f."""
    return theta * f(x) + (1 - theta) * f(y) - f(theta * x + (1 - theta) * y)


def chord_search(f, low, high, trials, rng):
    """The smallest chord gap over `trials` random chords drawn from rng: negative disproves convexity."""
    low, high = np.asarray(low, dtype=float), np.asarray(high, dtype=float)
    shape = (trials,) + low.shape
    xs, ys = rng.uniform(low, high, shape), rng.uniform(low, high, shape)
    thetas = rng.uniform(0.0, 1.0, trials)
    return float(min(chord_gap(f, x, y, t) for x, y, t in zip(xs, ys, thetas)))


def curvature_verdict(hessian, tol=1e-10):
    """'convex', 'concave', 'linear' or 'neither' from the eigenvalues of a symmetric Hessian."""
    eigenvalues = np.linalg.eigvalsh(np.asarray(hessian, dtype=float))
    low, high = eigenvalues[0], eigenvalues[-1]
    if abs(low) <= tol and abs(high) <= tol:
        return "linear"
    if low >= -tol:
        return "convex"
    if high <= tol:
        return "concave"
    return "neither"


def jensen_gap(f, values, weights):
    """sum(w f(x)) - f(sum(w x)): at least zero for convex f, at most zero for concave f."""
    values, weights = np.asarray(values, dtype=float), np.asarray(weights, dtype=float)
    if (weights < 0).any() or abs(weights.sum() - 1) > 1e-9:
        raise ValueError("weights must be non-negative and add up to one")
    return float((weights * f(values)).sum() - f((weights * values).sum()))


# Try your functions here. Run executes this file; Submit assesses the functions.
rng = np.random.default_rng(20261201)
print("x^3 on [-1, 1]:", chord_search(lambda x: x**3, -1.0, 1.0, 1000, rng))
print("x^2 on [-1, 1]:", chord_search(lambda x: x**2, -1.0, 1.0, 1000, rng))
print(curvature_verdict(2 * np.array([[0.04, 0.01], [0.01, 0.09]])), curvature_verdict(np.array([[0.04, 0.05], [0.05, 0.04]])))
print(jensen_gap(np.log1p, [0.5, -0.5], [0.5, 0.5]))
