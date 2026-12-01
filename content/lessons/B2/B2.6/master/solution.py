# Assessment: two goals, two pots.
import numpy as np
from scipy.optimize import brentq, minimize

CALLAHAN = {
    "s50": (0.08, 0.15),        # school pot, retirement pot
    "width": (0.015, 0.03),
    "value": (1.0, 1.5),
    "spill": 0.3,
    "trade_off": 2.0,
    "upper": (0.2, 0.3),
}


def _curves(x, case):
    """The two chances at x, with their first and second derivatives (each value-weighted)."""
    s1, s2 = float(x[0]), float(x[1])
    out = []
    for level, s50, w, v in ((s1, case["s50"][0], case["width"][0], case["value"][0]),
                             (s2 + case["spill"] * s1, case["s50"][1], case["width"][1], case["value"][1])):
        p = 1 / (1 + np.exp(-(level - s50) / w))
        out.append((v * p, v * p * (1 - p) / w, v * p * (1 - p) * (1 - 2 * p) / w**2))
    return out


def objective(x, case):
    """U = v1 p1(s1) + v2 p2(s2 + spill s1) - lambda (s1 + s2)."""
    (a, _, _), (b, _, _) = _curves(x, case)
    return float(a + b - case["trade_off"] * (x[0] + x[1]))


def gradient(x, case):
    """dU/ds1 = v1 p1' + spill v2 p2' - lambda; dU/ds2 = v2 p2' - lambda (chain rule through u)."""
    (_, d1, _), (_, d2, _) = _curves(x, case)
    lam, k = case["trade_off"], case["spill"]
    return np.array([d1 + k * d2 - lam, d2 - lam])


def hessian(x, case):
    """Second partials: the retirement curve's curvature reaches s1 through the spill, hence the cross term."""
    (_, _, c1), (_, _, c2) = _curves(x, case)
    k = case["spill"]
    return np.array([[c1 + k * k * c2, k * c2], [k * c2, c2]])


def _logistic_roots(value, width, s50, target):
    """Levels where value * p'(x) = target: p(1 - p) = target * width / value."""
    k = target * width / value
    if k <= 0 or k > 0.25:
        return []
    root = np.sqrt(1 - 4 * k)
    return [s50 + width * np.log(p / (1 - p)) for p in ((1 - root) / 2, (1 + root) / 2)]


def classify(matrix, tol=1e-9):
    eigenvalues = np.linalg.eigvalsh(matrix)
    if (eigenvalues > tol).all():
        return "minimum"
    if (eigenvalues < -tol).all():
        return "maximum"
    if (eigenvalues > tol).any() and (eigenvalues < -tol).any():
        return "saddle"
    return "inconclusive"


def _inside(x, case):
    return 0 <= x[0] <= case["upper"][0] and 0 <= x[1] <= case["upper"][1]


def stationary_points(case):
    """dU/ds2 = 0 fixes u; then dU/ds1 = 0 becomes v1 p1'(s1) = lambda (1 - spill). Pair the roots."""
    lam, k = case["trade_off"], case["spill"]
    levels = _logistic_roots(case["value"][1], case["width"][1], case["s50"][1], lam)
    rates = _logistic_roots(case["value"][0], case["width"][0], case["s50"][0], lam * (1 - k))
    points = []
    for s1 in rates:
        for u in levels:
            x = np.array([s1, u - k * s1])
            if _inside(x, case):
                points.append((x, classify(hessian(x, case))))
    return points


def _edge_candidates(case, n=2000):
    """On each edge one variable is fixed: its stationary points (sign changes of the free partial) and its corners."""
    found = [np.array([a, b], dtype=float) for a in (0.0, case["upper"][0]) for b in (0.0, case["upper"][1])]
    for fixed in (0, 1):
        free = 1 - fixed
        for level in (0.0, case["upper"][fixed]):
            def point(t):
                x = np.zeros(2)
                x[fixed], x[free] = level, t
                return x
            slope = lambda t: gradient(point(t), case)[free]
            grid = np.linspace(0.0, case["upper"][free], n + 1)
            values = [slope(t) for t in grid]
            for i in range(n):
                if values[i] * values[i + 1] < 0:
                    found.append(point(brentq(slope, grid[i], grid[i + 1], xtol=1e-14)))
    return found


def global_best(case):
    """Largest U over the box: interior maxima, every edge's stationary points and the corners."""
    candidates = [x for x, kind in stationary_points(case) if kind == "maximum"] + _edge_candidates(case)
    best = max(candidates, key=lambda x: objective(x, case))
    return best, objective(best, case)


CALLAHAN_BEST = global_best(CALLAHAN)
result = minimize(lambda x: -objective(x, CALLAHAN), x0=[0.1, 0.2], jac=lambda x: -gradient(x, CALLAHAN))
SCIPY_POINT = result.x

for x, kind in stationary_points(CALLAHAN):
    print(f"{kind:8} s1 = {x[0]:.4f}, s2 = {x[1]:.4f}, U = {objective(x, CALLAHAN):+.4f}")
print("Global best", CALLAHAN_BEST[0].round(4), round(CALLAHAN_BEST[1], 4), "| scipy", SCIPY_POINT.round(4))
