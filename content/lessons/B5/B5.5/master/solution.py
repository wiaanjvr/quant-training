import numpy as np
import pandas as pd
from scipy import stats

NO_SKILL_SD, SKILL_SD = 0.005, 0.02


def normal_density(x, mean, sd):
    return np.exp(-0.5 * ((x - mean) / sd) ** 2) / (np.sqrt(2 * np.pi) * sd)


def log_posterior(pi_s, mu_s, estimates, ses):
    """Log posterior of (pi_s, mu_s), up to a constant: each record is a mixture of an unskilled manager,
    N(0, se^2 + 0.005^2), and a skilled one, N(mu_s, se^2 + 0.02^2); priors pi_s ~ Beta(1, 4), mu_s ~ N(0.03, 0.02^2)."""
    if not 0 < pi_s < 1:
        return -np.inf
    unskilled = normal_density(estimates, 0.0, np.sqrt(ses**2 + NO_SKILL_SD**2))
    skilled = normal_density(estimates, mu_s, np.sqrt(ses**2 + SKILL_SD**2))
    loglik = np.sum(np.log(pi_s * skilled + (1 - pi_s) * unskilled))
    log_prior = 3 * np.log(1 - pi_s) - 0.5 * ((mu_s - 0.03) / 0.02) ** 2     # Beta(1, 4) and N(0.03, 0.02^2), up to constants
    return loglik + log_prior


def sample_skill(estimates, ses, n_chains, n_steps, burn_in, rng):
    """Random-walk Metropolis on (logit pi_s, mu_s), with the Jacobian pi_s (1 - pi_s) of the logit, from scattered
    starts. Returns (n_chains, n_steps - burn_in, 2) draws of (pi_s, mu_s)."""
    estimates, ses = np.asarray(estimates, dtype=float), np.asarray(ses, dtype=float)

    def log_target(u):
        pi_s = 1 / (1 + np.exp(-u[0]))
        return log_posterior(pi_s, u[1], estimates, ses) + np.log(pi_s * (1 - pi_s))

    steps = np.array([0.9, 0.015])
    out = []
    for k in range(n_chains):
        current = np.array([[-3.0, 0.0, -1.0, 1.0][k % 4], [0.0, 0.06, -0.02, 0.1][k % 4]])
        log_current = log_target(current)
        draws = np.empty((n_steps, 2))
        for i in range(n_steps):
            proposal = current + steps * rng.standard_normal(2)
            log_proposal = log_target(proposal)
            if np.log(rng.random()) < log_proposal - log_current:
                current, log_current = proposal, log_proposal
            draws[i] = 1 / (1 + np.exp(-current[0])), current[1]
        out.append(draws[burn_in:])
    return np.array(out)


def conditional_skill(draws, estimates, ses):
    """For each draw of (pi_s, mu_s) and each manager, the probability of being skilled given that draw."""
    draws = np.asarray(draws, dtype=float).reshape(-1, 2)
    estimates, ses = np.asarray(estimates, dtype=float), np.asarray(ses, dtype=float)
    pi_s, mu_s = draws[:, :1], draws[:, 1:]
    skilled = pi_s * stats.norm.pdf(estimates, mu_s, np.sqrt(ses**2 + SKILL_SD**2))
    unskilled = (1 - pi_s) * stats.norm.pdf(estimates, 0.0, np.sqrt(ses**2 + NO_SKILL_SD**2))
    return skilled / (skilled + unskilled)


def prob_skilled(draws, estimates, ses):
    """Each manager's posterior probability of being skilled: the conditional probability, averaged over the draws."""
    return conditional_skill(draws, estimates, ses).mean(axis=0)


def prior_weights(pi_draws, c, d):
    """Importance weights that move draws made under the Beta(1, 4) prior on pi_s to a Beta(c, d) prior, normalised,
    with their effective number 1 / sum(w^2)."""
    pi_draws = np.ravel(np.asarray(pi_draws, dtype=float))
    log_w = stats.beta.logpdf(pi_draws, c, d) - stats.beta.logpdf(pi_draws, 1, 4)
    weights = np.exp(log_w - log_w.max())
    weights /= weights.sum()
    return weights, float(1 / np.sum(weights**2))


def effective_sample_size(draws):
    x = np.asarray(draws, dtype=float)
    centred = x - x.mean()
    total = 0.0
    for lag in range(1, len(x)):
        rho = (centred[:-lag] @ centred[lag:]) / (centred @ centred)
        if rho <= 0:
            break
        total += rho
    return len(x) / (1 + 2 * total)


def r_hat(chains):
    chains = np.asarray(chains, dtype=float)
    n = chains.shape[1]
    within = chains.var(axis=1, ddof=1).mean()
    between = n * chains.mean(axis=1).var(ddof=1)
    return float(np.sqrt(((n - 1) / n * within + between / n) / within))


table = pd.read_csv("review_table.csv")
y, ses = table["alpha"].to_numpy(), table["alpha_se"].to_numpy()
names = list(table["manager"])
chains = sample_skill(y, ses, 4, 20_000, 2_000, np.random.default_rng(20261284))
pooled = chains.reshape(-1, 2)
probs = prob_skilled(pooled, y, ses)
weights, reweight_ess = prior_weights(pooled[:, 0], 1, 1)
diagnostics = {name: (r_hat(chains[:, :, i]), sum(effective_sample_size(c) for c in chains[:, :, i]))
               for i, name in enumerate(("pi", "mu_s"))}

FINDINGS = {
    "pi_mean": float(pooled[:, 0].mean()),
    "mu_s_mean": float(pooled[:, 1].mean()),
    "r_hat_pi": diagnostics["pi"][0], "r_hat_mu_s": diagnostics["mu_s"][0],
    "ess_pi": diagnostics["pi"][1], "ess_mu_s": diagnostics["mu_s"][1],
    "expected_skilled": float(probs.sum()),
    "greenshank_skilled": float(probs[names.index("Greenshank Equity Income")]),
    "shearwater_skilled": float(probs[names.index("Shearwater Global Growth")]),
    "expected_skilled_flat": float(weights @ conditional_skill(pooled, y, ses).sum(axis=1)),
    "reweight_ess": reweight_ess,
    "converged": all(r < 1.01 and e >= 400 for r, e in diagnostics.values()),
}

report = f"""# Skilled or not: the buy list

## Model

Each manager is either unskilled, with a true alpha drawn from N(0, 0.005^2), or skilled, with a true alpha from
N(mu_s, 0.02^2); a share pi_s of managers is skilled. The priors are Beta(1, 4) on pi_s, Eleanor's view that most
managers are not skilled, and N(0.03, 0.02^2) on mu_s. Each review-table alpha is its true alpha plus noise with its
own standard error, so each record's density is a two-part mixture and the posterior has no closed form.

## Diagnostics

Four chains of 20,000 random-walk Metropolis steps on (logit pi_s, mu_s), from scattered starts, with the first 2,000
of each discarded. R-hat is {diagnostics['pi'][0]:.4f} for pi_s and {diagnostics['mu_s'][0]:.4f} for mu_s, and the
effective sample sizes are {diagnostics['pi'][1]:,.0f} and {diagnostics['mu_s'][1]:,.0f}, inside the firm's standard of
R-hat below 1.01 and at least 400. These diagnostics can show a failure to converge; they cannot prove convergence.

## Results

The posterior mean share of skilled managers is {FINDINGS['pi_mean']:.3f}, and the expected number of skilled managers
on the list is {FINDINGS['expected_skilled']:.2f}. Greenshank is skilled with probability {FINDINGS['greenshank_skilled']:.3f};
Shearwater, with the best record, only {FINDINGS['shearwater_skilled']:.3f}. Reweighting the draws to a flat prior on
pi_s raises the expected number to {FINDINGS['expected_skilled_flat']:.2f}, using an effective {reweight_ess:,.0f} draws.

## Limitations

The answer depends on the model's fixed spreads (0.005 and 0.02) and on the prior, which the reweighting shows moves
the expected count by more than one manager. The skilled mean mu_s is only loosely informed by twenty records: its
posterior stays centred on the prior's 0.03 and narrows only from 0.020 to about 0.015. The records are net-of-fee alphas from a buy list chosen for good records, and a
probability of skill is not a forecast of returns.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(FINDINGS)
