import numpy as np

EQUITY = [-0.20, 0.06, 0.18]   # rows
GOLD = [-0.18, 0.02, 0.26]     # columns
JOINT = [[0.02, 0.05, 0.08],
         [0.10, 0.30, 0.10],
         [0.13, 0.17, 0.05]]


def marginals(joint):
    """Row and column totals: the distributions of X and of Y on their own."""
    joint = np.asarray(joint, dtype=float)
    if (joint < 0).any() or abs(joint.sum() - 1) > 1e-9:
        raise ValueError("a joint distribution has non-negative cells that add up to 1")
    return joint.sum(axis=1), joint.sum(axis=0)


def conditional_y(joint, i):
    """The distribution of Y given that X takes its i-th value: row i rescaled to add up to 1."""
    p_x, _ = marginals(joint)
    if p_x[i] == 0:
        raise ValueError("cannot condition on a value with probability 0")
    return np.asarray(joint, dtype=float)[i] / p_x[i]


def conditional_means(joint, y_values):
    """E[Y | X = x] for each row."""
    y = np.asarray(y_values, dtype=float)
    return np.array([(y * conditional_y(joint, i)).sum() for i in range(len(np.asarray(joint)))])


def mean_and_variance(values, probs):
    """Mean and variance of one margin."""
    values = np.asarray(values, dtype=float)
    mu = (values * probs).sum()
    return mu, ((values - mu) ** 2 * probs).sum()


def covariance(joint, x_values, y_values):
    """Cov(X, Y): the product of the two deviations, weighted by each cell's probability."""
    p_x, p_y = marginals(joint)
    mu_x, _ = mean_and_variance(x_values, p_x)
    mu_y, _ = mean_and_variance(y_values, p_y)
    joint = np.asarray(joint, dtype=float)
    total = 0.0
    for i, x in enumerate(x_values):
        for j, y in enumerate(y_values):
            total += (x - mu_x) * (y - mu_y) * joint[i, j]
    return float(total)


def correlation(joint, x_values, y_values):
    """Covariance divided by both standard deviations: always between -1 and 1."""
    p_x, p_y = marginals(joint)
    _, var_x = mean_and_variance(x_values, p_x)
    _, var_y = mean_and_variance(y_values, p_y)
    return covariance(joint, x_values, y_values) / float(np.sqrt(var_x * var_y))


def mix_sd(joint, x_values, y_values, w):
    """Standard deviation of wX + (1 - w)Y, from Var(aX + bY) = a^2 Var X + b^2 Var Y + 2ab Cov(X, Y)."""
    p_x, p_y = marginals(joint)
    _, var_x = mean_and_variance(x_values, p_x)
    _, var_y = mean_and_variance(y_values, p_y)
    cov = covariance(joint, x_values, y_values)
    return float(np.sqrt(w**2 * var_x + (1 - w) ** 2 * var_y + 2 * w * (1 - w) * cov))


p_x, p_y = marginals(JOINT)
print("Equities:", p_x.round(2), "Gold:", p_y.round(2))
print("E[gold | equity year]:", conditional_means(JOINT, GOLD).round(4))
print(f"Correlation {correlation(JOINT, EQUITY, GOLD):.3f}")
for w in (1.0, 0.0, 0.8):
    print(f"{w:.0%} equities: standard deviation {mix_sd(JOINT, EQUITY, GOLD, w):.2%}")
