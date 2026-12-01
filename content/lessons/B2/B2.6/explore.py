# Explore: the Abiodun family's savings rate, and a surface with a saddle. Nothing here is graded.
import numpy as np
from scipy.optimize import brentq, minimize

s50, width = 0.15, 0.03       # research's chance-of-funding curve: an even chance at a 15% savings rate
trade_off = 2.0               # lambda: the chance an extra unit of savings rate must buy to be worth it
s_max = 0.35                  # the most the family could save, as a share of income


def chance(s):
    """Chance that school fees and retirement are both funded at savings rate s."""
    return 1 / (1 + np.exp(-(s - s50) / width))


def objective(s):
    """U(s) = p(s) - lambda s: the chance, less what saving costs, in the same units."""
    return chance(s) - trade_off * s


def slope(s):
    """U'(s) = p(1 - p) / w - lambda, from the chain rule."""
    p = chance(s)
    return p * (1 - p) / width - trade_off


# Stationary points: sign changes of the slope on a grid, each refined with brentq.
grid = np.linspace(0, s_max, 701)
signs = np.sign(slope(grid))
roots = [brentq(slope, grid[i], grid[i + 1]) for i in range(len(grid) - 1) if signs[i] * signs[i + 1] < 0]
candidates = [0.0, *roots, s_max]
for s in candidates:
    print(f"s = {s:.4f}   U = {objective(s):+.4f}")
best = max(candidates, key=objective)
print(f"Best on [0, {s_max}]: s = {best:.4f}, chance {chance(best):.1%}")


# A surface with two stationary points, at (1, 0) and (-1, 0).
def g(x, y):
    return x**3 - 3 * x + y**2


def g_hessian(x, y):
    return np.array([[6 * x, 0.0], [0.0, 2.0]])
