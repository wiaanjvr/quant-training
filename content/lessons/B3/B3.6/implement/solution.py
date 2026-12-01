import numpy as np

PENHALLOW = ([-0.10, 0.00, 0.06, 0.12, 0.19], [0.10, 0.20, 0.35, 0.25, 0.10])
COBHAM = ([-0.46, -0.15, 0.08, 0.12, 0.16], [0.05, 0.10, 0.30, 0.35, 0.20])


def validated(values, probs):
    """Both inputs as float arrays, after checking that they describe a distribution."""
    values, probs = np.asarray(values, dtype=float), np.asarray(probs, dtype=float)
    if values.shape != probs.shape:
        raise ValueError("values and probabilities must have the same length")
    if (probs < 0).any() or abs(probs.sum() - 1) > 1e-9:
        raise ValueError("probabilities must be non-negative and add up to 1")
    return values, probs


def central_moment(values, probs, k):
    """E[(X - mu)^k] by LOTUS: each deviation to the k-th power, weighted by its probability."""
    values, probs = validated(values, probs)
    mu = (values * probs).sum()
    return float(((values - mu) ** k * probs).sum())


def variance(values, probs):
    """Variance of a discrete random variable, E[(X - mu)^2]."""
    return central_moment(values, probs, 2)


def std_dev(values, probs):
    """Standard deviation: the square root of the variance, in the units of X."""
    return float(np.sqrt(variance(values, probs)))


def skewness(values, probs):
    """Standardised third central moment; negative for a long left tail."""
    var = variance(values, probs)
    if var == 0:
        raise ValueError("skewness is undefined for a variable with zero variance")
    return central_moment(values, probs, 3) / var**1.5


def excess_kurtosis(values, probs):
    """Standardised fourth central moment less 3: positive for tails fatter than a normal's."""
    var = variance(values, probs)
    if var == 0:
        raise ValueError("kurtosis is undefined for a variable with zero variance")
    return central_moment(values, probs, 4) / var**2 - 3


for name, (values, probs) in (("Penhallow", PENHALLOW), ("Cobham", COBHAM)):
    mean = float((np.asarray(values) * np.asarray(probs)).sum())
    print(f"{name}: expected return {mean:.2%}, standard deviation {std_dev(values, probs):.2%}, "
          f"skewness {skewness(values, probs):.2f}, excess kurtosis {excess_kurtosis(values, probs):.2f}")
