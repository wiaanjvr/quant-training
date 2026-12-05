import numpy as np
import pandas as pd
from scipy import stats


def conditional(estimates, ses, tau):
    """Given tau: mu's posterior N(m, V) under a flat prior, and the log of the marginal density of the records with
    mu integrated out, up to a constant."""
    variances = ses**2 + tau**2
    V = 1 / np.sum(1 / variances)
    mu_tau = V * np.sum(estimates / variances)
    log_marginal = 0.5 * np.log(V) - 0.5 * np.sum(np.log(variances)) - 0.5 * np.sum((estimates - mu_tau) ** 2 / variances)
    return mu_tau, V, log_marginal


def tau_posterior(estimates, standard_errors, prior_scale, grid):
    """Posterior probabilities of tau on the grid: half-normal prior on tau, flat prior on mu."""
    y, ses = np.asarray(estimates, dtype=float), np.asarray(standard_errors, dtype=float)
    log_post = np.array([stats.halfnorm.logpdf(tau, scale=prior_scale) + conditional(y, ses, tau)[2] for tau in grid])
    weights = np.exp(log_post - log_post.max())
    return weights / weights.sum()


def manager_posteriors(estimates, standard_errors, prior_scale, grid):
    """Posterior means of tau, mu and each manager's alpha, and P(alpha_j > 0), averaging over the tau grid."""
    y, ses = np.asarray(estimates, dtype=float), np.asarray(standard_errors, dtype=float)
    probs = tau_posterior(y, ses, prior_scale, grid)
    mu_mean, means, positive = 0.0, np.zeros(len(y)), np.zeros(len(y))
    for p, tau in zip(probs, grid):
        mu_tau, V, _ = conditional(y, ses, tau)
        shrink = ses**2 / (ses**2 + tau**2)
        mean = shrink * mu_tau + (1 - shrink) * y                  # E[a_j | tau, data], mu integrated out
        var = ses**2 * tau**2 / (ses**2 + tau**2) + shrink**2 * V  # Var[a_j | tau, data]
        mu_mean += p * mu_tau
        means += p * mean
        positive += p * stats.norm.sf(0, mean, np.sqrt(var))
    return {"tau_mean": float(probs @ np.asarray(grid)), "mu_mean": float(mu_mean), "means": means,
            "prob_positive": positive}


def best_record_check(estimates, standard_errors, prior_scale, grid, n_rep, rng):
    """Posterior predictive p-value of the largest estimate: replicate tau, mu, the true alphas, then the records."""
    y, ses = np.asarray(estimates, dtype=float), np.asarray(standard_errors, dtype=float)
    grid = np.asarray(grid, dtype=float)
    probs = tau_posterior(y, ses, prior_scale, grid)
    taus = rng.choice(grid, size=n_rep, p=probs)
    m_and_v = {tau: conditional(y, ses, tau)[:2] for tau in np.unique(taus)}
    centres = np.array([m_and_v[t][0] for t in taus])
    V = np.array([m_and_v[t][1] for t in taus])
    mus = rng.normal(centres, np.sqrt(V))
    alphas = rng.normal(mus[:, None], taus[:, None], (n_rep, len(y)))
    records = rng.normal(alphas, ses)
    return float(np.mean(records.max(axis=1) >= y.max()))


table = pd.read_csv("review_table.csv").set_index("manager")
y, ses = table["alpha"].to_numpy(), table["alpha_se"].to_numpy()
grid = np.arange(0, 0.08 + 1e-12, 0.0005)
names = list(table.index)
SW, GS = names.index("Shearwater Global Growth"), names.index("Greenshank Equity Income")

results = {label: manager_posteriors(y, ses, scale, grid)
           for label, scale in (("sceptic", 0.005), ("central", 0.02), ("wide", 0.05))}
leaders = {names[int(np.argmax(r["means"]))] for r in results.values()}
ppc = best_record_check(y, ses, 0.02, grid, 20_000, np.random.default_rng(20261256))

FINDINGS = {f"tau_mean_{label}": r["tau_mean"] for label, r in results.items()}
FINDINGS.update({f"shearwater_{label}": float(r["means"][SW]) for label, r in results.items()})
FINDINGS.update({f"greenshank_{label}": float(r["means"][GS]) for label, r in results.items()})
FINDINGS.update({
    "leader_robust": len(leaders) == 1,
    "ppc_best_record": ppc,
    "model_fits_best_record": bool(0.05 <= ppc <= 0.95),
    "caveat": "Every figure assumes the twenty managers are exchangeable draws from one normal population. The best "
              "record looks ordinary under that model, but a normal population cannot tell a genuinely skilled manager "
              "from a lucky one, and the buy list was chosen for its good records.",
})
for label, r in results.items():
    print(label, round(r["tau_mean"], 5), round(r["mu_mean"], 5), np.round(r["means"][[SW, GS]], 4), np.round(r["prob_positive"][[SW, GS]], 3))
print(FINDINGS)
