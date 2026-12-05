# Explore: proving the tools on a posterior with a known answer. Nothing here is graded.
import numpy as np


def log_kittiwake(theta):
    """Kittiwake's posterior for annual alpha, N(0.0142, 0.0192^2), up to a constant."""
    return -0.5 * ((theta[0] - 0.0142) / 0.0192) ** 2


def metropolis(log_target, start, step, n_steps, rng):
    current = np.array(start, dtype=float)
    log_current = log_target(current)
    chain, accepted = np.empty((n_steps, len(current))), 0
    for i in range(n_steps):
        proposal = current + step * rng.standard_normal(len(current))
        log_proposal = log_target(proposal)
        if np.log(rng.random()) < log_proposal - log_current:
            current, log_current = proposal, log_proposal
            accepted += 1
        chain[i] = current
    return chain, accepted / n_steps


def effective_sample_size(draws):
    centred = np.asarray(draws, dtype=float) - np.mean(draws)
    total = 0.0
    for lag in range(1, len(centred)):
        rho = (centred[:-lag] @ centred[lag:]) / (centred @ centred)
        if rho <= 0:
            break
        total += rho
    return len(centred) / (1 + 2 * total)


def r_hat(chains):
    chains = np.asarray(chains, dtype=float)
    n = chains.shape[1]
    within = chains.var(axis=1, ddof=1).mean()
    between = n * chains.mean(axis=1).var(ddof=1)
    return np.sqrt(((n - 1) / n * within + between / n) / within)


rng = np.random.default_rng(20261288)
step = 0.046                                             # about 2.4 posterior standard deviations
chain, rate = metropolis(log_kittiwake, [0.0142], step, 20_000, rng)
x = chain[:, 0]
ess = effective_sample_size(x)
print(f"acceptance {rate:.3f}; mean {x.mean():.5f} +- {x.std(ddof=1) / np.sqrt(ess):.5f}; sd {x.std(ddof=1):.5f}; "
      f"ESS {ess:.0f} of {len(x)}")
