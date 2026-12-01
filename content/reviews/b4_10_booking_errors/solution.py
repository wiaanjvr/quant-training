import numpy as np


def paired_change_test(before, after, n_perm, rng):
    """Mean change per desk and its two-sided sign-flip p-value."""
    change = np.asarray(after, dtype=float) - np.asarray(before, dtype=float)
    flipped = (rng.choice([-1.0, 1.0], size=(n_perm, len(change))) * change).mean(axis=1)
    p = (1 + np.sum(np.abs(flipped) >= abs(change.mean()) - 1e-12)) / (n_perm + 1)
    return float(change.mean()), float(p)


before = [7, 4, 9, 5, 6, 8, 3, 10, 6, 5, 7, 4]
after = [5, 4, 6, 5, 3, 7, 4, 6, 5, 2, 6, 4]
print(paired_change_test(before, after, 20_000, np.random.default_rng(20261201)))
