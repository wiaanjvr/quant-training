"""B5.5 Implement: the standard errors its moment checks use. The brief fixes the sampler (random-walk Metropolis with
normal steps), so the sampling distribution of a chain's moments, for a given target, step, start and length, is the
same for every correct implementation. A chain's own effective sample size understates these standard errors.

    backend/sandbox/.venv/bin/python content/datasets/generators/lesson_files/b5a/b5_5_check_constants.py

Runs 40,000 chains of each check side by side (a few minutes). Over this seed and two others, the standard
deviations of the mean and of the mean squared deviation about the true mean were:
    kittiwake (N(0.0142, 0.0192^2), step 0.046, from 0.0142, 50,000 steps): 0.000180-0.000181 and 5.02e-6-5.06e-6
    two_d (correlated 2-d normal, steps 2.0 and 2.8, from 0, 60,000 steps): coordinate 0 0.0123-0.0124 and 0.0163-0.0164;
        coordinate 1 0.0174-0.0175 and 0.0324-0.0329
    gamma (Gamma(3, 1), step 2.0, from 3.0, 60,000 steps): 0.0216-0.0219 and 0.0845-0.0854
The check uses the largest of each. With them, a deviation beyond 4.5 standard errors (5 for the right-skewed Gamma
variance) occurred in at most about 1 chain in 20,000 for each moment.
"""
import numpy as np

COV = np.array([[1.0, 0.6], [0.6, 2.0]])
PREC = np.linalg.inv(COV)


def gamma_log(x):
    out = np.full(len(x), -np.inf)
    ok = x[:, 0] > 0
    out[ok] = 2 * np.log(x[ok, 0]) - x[ok, 0]
    return out


CASES = {
    "kittiwake": (lambda x: -0.5 * ((x[:, 0] - 0.0142) / 0.0192) ** 2, [0.0142], [0.046], 50_000, [(0.0142, 0.0192**2)]),
    "two_d": (lambda x: -0.5 * np.einsum("ij,jk,ik->i", x, PREC, x), [0.0, 0.0], [2.0, 2.8], 60_000, [(0.0, 1.0), (0.0, 2.0)]),
    "gamma": (gamma_log, [3.0], [2.0], 60_000, [(3.0, 3.0)]),
}
rng = np.random.default_rng(20261294)
m = 40_000
for name, (log_target, start, step, n, truths) in CASES.items():
    x = np.tile(np.asarray(start, float), (m, 1))
    lp = log_target(x)
    sums = np.zeros((m, len(start), 2))
    for _ in range(n):
        prop = x + np.asarray(step) * rng.standard_normal(x.shape)
        lq = log_target(prop)
        accept = np.log(rng.random(m)) < lq - lp
        x, lp = np.where(accept[:, None], prop, x), np.where(accept, lq, lp)
        for i, (mean, _) in enumerate(truths):
            sums[:, i, 0] += x[:, i]
            sums[:, i, 1] += (x[:, i] - mean) ** 2
    for i, (mean, variance) in enumerate(truths):
        for k, (label, truth) in enumerate((("mean", mean), ("variance", variance))):
            values = sums[:, i, k] / n
            sd = values.std(ddof=1)
            z = np.abs(values - truth) / sd
            print(f"{name} coordinate {i} {label}: sd {sd:.4g}; beyond 4.5 sd {(z > 4.5).mean():.1e}, beyond 5 sd "
                  f"{(z > 5).mean():.1e}")
