import numpy as np


def two_asset_min_variance(sd1, sd2, rho):
    """(w1, w2, variance, multiplier) from the Lagrange conditions; the multiplier is twice the variance."""
    cov12 = rho * sd1 * sd2
    spread = sd1**2 + sd2**2 - 2 * cov12
    w1 = (sd2**2 - cov12) / spread
    variance = (sd1**2 * sd2**2 - cov12**2) / spread
    return w1, 1 - w1, variance, 2 * variance


def min_variance(cov, budget=1.0):
    """(weights, multiplier): solve 2 cov w - lambda 1 = 0 and sum(w) = budget as one linear system."""
    n = len(cov)
    system = np.zeros((n + 1, n + 1))
    system[:n, :n] = 2 * np.asarray(cov, dtype=float)
    system[:n, n] = -1.0
    system[n, :n] = 1.0
    rhs = np.zeros(n + 1)
    rhs[n] = budget
    solution = np.linalg.solve(system, rhs)
    return solution[:n], float(solution[n])


def min_variance_for_return(cov, mu, target):
    """(weights, lambda, gamma): stationarity 2 cov w = lambda 1 + gamma mu, a budget of one, return = target."""
    n = len(cov)
    mu = np.asarray(mu, dtype=float)
    system = np.zeros((n + 2, n + 2))
    system[:n, :n] = 2 * np.asarray(cov, dtype=float)
    system[:n, n] = -1.0
    system[:n, n + 1] = -mu
    system[n, :n] = 1.0
    system[n + 1, :n] = mu
    rhs = np.zeros(n + 2)
    rhs[n], rhs[n + 1] = 1.0, target
    solution = np.linalg.solve(system, rhs)
    return solution[:n], float(solution[n]), float(solution[n + 1])


def target_sensitivity(cov, mu, target, h):
    """d(least variance)/d(target) by a central difference: the return constraint's shadow price."""
    def least(t):
        w = min_variance_for_return(cov, mu, t)[0]
        return float(w @ cov @ w)
    return (least(target + h) - least(target - h)) / (2 * h)


# Try your functions here. Run executes this file; Submit assesses the functions.
print(two_asset_min_variance(0.20, 0.10, 0.0))
vol = np.array([0.16, 0.06, 0.15])
cov = np.outer(vol, vol) * np.array([[1.0, 0.2, 0.0], [0.2, 1.0, 0.1], [0.0, 0.1, 1.0]])
mu = np.array([0.07, 0.035, 0.04])
weights, lam = min_variance(cov)
print(weights.round(4), lam, (2 * cov @ weights).round(6))
weights, lam, gamma = min_variance_for_return(cov, mu, 0.05)
print(weights.round(4), lam, gamma, target_sensitivity(cov, mu, 0.05, 1e-5))
