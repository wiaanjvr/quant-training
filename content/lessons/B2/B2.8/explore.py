# Explore: chords, a stitched correlation matrix, and volatility drag. Nothing here is graded.
import numpy as np

rng = np.random.default_rng(20261201)


def chord_search(f, low, high, trials, rng):
    """Smallest chord gap theta f(x) + (1 - theta) f(y) - f(theta x + (1 - theta) y) over random chords."""
    x, y, theta = rng.uniform(low, high, trials), rng.uniform(low, high, trials), rng.uniform(0, 1, trials)
    return float((theta * f(x) + (1 - theta) * f(y) - f(theta * x + (1 - theta) * y)).min())


f = lambda x: x**2
worst = chord_search(f, -1.0, 1.0, 2000, rng)
print(f"Smallest chord gap found: {worst:.6f}")

# Research's assumptions for equities, government bonds, gold and listed property: volatilities and correlations.
vol = np.array([0.16, 0.06, 0.15, 0.19])
consistent = np.array([[1.0, 0.2, 0.0, 0.6],
                       [0.2, 1.0, 0.1, 0.2],
                       [0.0, 0.1, 1.0, 0.05],
                       [0.6, 0.2, 0.05, 1.0]])
# Naledi's version: the equity-property pair from the 2025 sell-off, the bond-property pair from the trust's factsheets.
stitched = consistent.copy()
stitched[0, 3] = stitched[3, 0] = 0.9
stitched[1, 3] = stitched[3, 1] = -0.3
cov_consistent = np.outer(vol, vol) * consistent
cov_stitched = np.outer(vol, vol) * stitched

# A fund's yearly returns: the average return against the growth that compounds.
path = np.array([0.20, -0.10, 0.15, 0.05])
growth = np.prod(1 + path) ** (1 / len(path)) - 1
print(f"Average return {path.mean():.2%}, compound growth {growth:.2%} a year")
