import numpy as np


def metropolis(log_target, start, step, n_steps, rng):
    """Random-walk Metropolis: normal proposals around the current state, accepted with probability
    min(1, target ratio); a rejected proposal repeats the current state in the chain."""
    current = np.array(start, dtype=float)
    log_current = log_target(current)
    chain = np.empty((n_steps, len(current)))
    accepted = 0
    for i in range(n_steps):
        proposal = current + step * rng.standard_normal(len(current))
        log_proposal = log_target(proposal)
        if np.log(rng.random()) < log_proposal - log_current:
            current, log_current = proposal, log_proposal
            accepted += 1
        chain[i] = current
    return chain, accepted / n_steps


def effective_sample_size(draws):
    """n / (1 + 2 x the sum of the positive autocorrelations, up to the first that is not positive)."""
    x = np.asarray(draws, dtype=float)
    n = len(x)
    centred = x - x.mean()
    variance = centred @ centred / n
    total = 0.0
    for lag in range(1, n):
        rho = (centred[:-lag] @ centred[lag:]) / n / variance
        if rho <= 0:
            break
        total += rho
    return n / (1 + 2 * total)


def r_hat(chains):
    """Gelman-Rubin: pooled variance estimate over the average within-chain variance, square-rooted."""
    chains = np.asarray(chains, dtype=float)
    n = chains.shape[1]
    within = chains.var(axis=1, ddof=1).mean()
    between = n * chains.mean(axis=1).var(ddof=1)
    return float(np.sqrt(((n - 1) / n * within + between / n) / within))


def log_kittiwake(theta):
    """Kittiwake's posterior for annual alpha, N(0.0142, 0.0192^2), up to a constant."""
    return -0.5 * ((theta[0] - 0.0142) / 0.0192) ** 2


chains, rates = [], []
for start, seed in zip((0.2, -0.2, 0.0, 0.1), (20261264, 20261265, 20261266, 20261267)):
    chain, rate = metropolis(log_kittiwake, [start], 0.046, 20_000, np.random.default_rng(seed))
    chains.append(chain[2000:, 0])
    rates.append(rate)
chains = np.array(chains)
ess = sum(effective_sample_size(c) for c in chains)
print(f"acceptance {np.mean(rates):.3f}; R-hat {r_hat(chains):.4f}; ESS {ess:.0f} of {chains.size}")
print(f"posterior mean {chains.mean():.5f} (Monte Carlo se {chains.std(ddof=1) / np.sqrt(ess):.5f}), sd {chains.std(ddof=1):.5f}; "
      f"closed form 0.0142 and 0.0192")
