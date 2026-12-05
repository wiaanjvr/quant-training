import numpy as np
from scipy import stats


def plain_estimate(payoff, n, rng):
    """Average of n payoffs of independent standard normals, with its standard error."""
    values = payoff(rng.standard_normal(n))
    return float(values.mean()), float(values.std(ddof=1) / np.sqrt(n))


def antithetic_estimate(payoff, n_pairs, rng):
    """Average over pairs (z, -z); the standard error comes from the n_pairs independent pair averages."""
    draws = rng.standard_normal(n_pairs)
    pairs = (payoff(draws) + payoff(-draws)) / 2
    return float(pairs.mean()), float(pairs.std(ddof=1) / np.sqrt(n_pairs))


def control_variate_estimate(payoff, control, control_mean, n, rng):
    """Payoffs adjusted by a control with a known mean, using the estimated optimal coefficient."""
    draws = rng.standard_normal(n)
    payoffs, controls = payoff(draws), control(draws)
    gamma = np.cov(payoffs, controls)[0, 1] / np.var(controls, ddof=1)
    adjusted = payoffs - gamma * (controls - control_mean)
    return float(adjusted.mean()), float(adjusted.std(ddof=1) / np.sqrt(n)), float(gamma)


def test_antithetic_linear_payoff_is_exact():
    # a payoff linear in z: every pair averages exactly the intercept, so the error is zero
    estimate, se = antithetic_estimate(lambda z: 2.0 + 3.0 * z, 1000, np.random.default_rng(1))
    assert abs(estimate - 2.0) < 1e-12
    assert se < 1e-12


def test_antithetic_symmetric_payoff_gains_nothing():
    # z^2 is the same for z and -z: the pair average is z^2, whose standard deviation is sqrt(2)
    estimate, se = antithetic_estimate(lambda z: z**2, 200_000, np.random.default_rng(2))
    assert abs(se - np.sqrt(2 / 200_000)) < 0.05 * np.sqrt(2 / 200_000)


def test_control_variate_removes_an_exact_relationship():
    # a payoff that is exactly 3 + 2 G is known exactly once E[G] is known
    growth = lambda z: np.exp(0.05 + 0.18 * z)
    mean_g = np.exp(0.05 + 0.18**2 / 2)
    estimate, se, gamma = control_variate_estimate(lambda z: 3.0 + 2.0 * growth(z), growth, mean_g, 1000,
                                                   np.random.default_rng(3))
    assert abs(estimate - (3.0 + 2.0 * mean_g)) < 1e-9
    assert abs(gamma - 2.0) < 1e-9


M, S = 0.05, 0.18
note = lambda z: np.maximum(np.exp(M + S * z) - 1, 0.0)
growth = lambda z: np.exp(M + S * z)
exact = np.exp(M + S**2 / 2) * stats.norm.cdf(M / S + S) - stats.norm.cdf(M / S)
rng = np.random.default_rng(20261217)
results = {
    "plain": plain_estimate(note, 200_000, rng),
    "antithetic": antithetic_estimate(note, 100_000, rng),
    "control variate": control_variate_estimate(note, growth, np.exp(M + S**2 / 2), 200_000, rng)[:2],
}
for name, (estimate, se) in results.items():
    print(f"{name:16s} {estimate:.5f}  se {se:.6f}  variance ratio {(results['plain'][1] / se) ** 2:.2f}")
print(f"exact {exact:.5f}")
