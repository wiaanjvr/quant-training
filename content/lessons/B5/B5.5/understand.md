# Markov Chain Monte Carlo

In B5.4 the manager hierarchy had one unknown left once $\mu$ was integrated out, so a grid of $\tau$ values did the
work. Eleanor's next model will not be so obliging. She believes most managers have no skill and a few have a lot:
each manager is either unskilled, with a true alpha near zero, or skilled, with an alpha around some $\mu_s$, and an
unknown share $\pi_s$ of managers are skilled. That posterior has no closed form, and models a little larger than it
defeat any grid. Ingrid's condition is blunt: she will not accept a sampler's output without proof that it has converged.

## A chain whose stationary distribution is the posterior

B5.3 started from a transition rule and found its stationary distribution. **Markov Chain Monte Carlo** (MCMC) runs
the other way: given a target density $\pi(\theta)$, here a posterior, build a transition rule whose stationary
distribution is $\pi$, run the chain, and average along it. By the law of large numbers for Markov chains, averages
along the chain converge to posterior expectations, however the chain started.

## The Metropolis-Hastings algorithm

From the current state $\theta$, propose $\theta'$ from a proposal density $q(\theta' \mid \theta)$, and accept it with
probability

$$
\min\left\{1,\ \frac{\pi(\theta')\, q(\theta \mid \theta')}{\pi(\theta)\, q(\theta' \mid \theta)}\right\}
$$

otherwise stay where you are, **and record the current state again**. A rejected proposal is information: it says the
chain should linger. Dropping rejections distorts the distribution; on Kittiwake's posterior it inflates the standard
deviation by 6%.

Only a ratio of $\pi$ appears, so the posterior's normalising constant, the integral nobody can compute, cancels.
Work with log densities. A **random-walk** proposal $\theta' = \theta + \epsilon Z$ with $Z$ standard normal is symmetric,
so the $q$ terms cancel too:

```python
proposal = x + step * rng.standard_normal(len(x))
if np.log(rng.random()) < log_target(proposal) - log_target(x):   # accept with probability min(1, ratio)
    x = proposal
chain[i] = x                                    # accepted or not, record where the chain is
```

The step size $\epsilon$ is a trade-off. For a normal target with standard deviation $\sigma$ the acceptance rate is
$\frac{2}{\pi}\arctan(2\sigma/\epsilon)$: 0.84 at $\epsilon = 0.5\sigma$, 0.44 at $\epsilon = 2.4\sigma$, 0.13 at
$\epsilon = 10\sigma$. Tiny steps are almost always accepted and go nowhere; huge ones are almost always rejected.

**Transformations need a Jacobian.** A positive parameter such as $\tau$ is easier to sample as $\log\tau$, and a
share such as $\pi_s$ as $\operatorname{logit}\pi_s = \log(\pi_s/(1 - \pi_s))$, because the random walk can then never
leave the allowed range. But the density of the new variable is not the old density evaluated there: if $u = \log\tau$,
then $p(u) = p(\tau)\,\tau$, and if $u = \operatorname{logit}\pi_s$, then $p(u) = p(\pi_s)\,\pi_s(1 - \pi_s)$. Forget the
extra term and the sampler targets the wrong distribution.

## Convergence diagnostics

A chain starts wherever it was put. Discard an initial **burn-in** before averaging, and then ask two questions.

**Has it forgotten its start?** Run several chains from deliberately scattered starting points and compare them. With
$m$ chains of $n$ draws, $W$ the average of the within-chain variances (`ddof=1`) and $B$ equal to $n$ times the
variance (`ddof=1`) of the chain means,

$$
\hat R = \sqrt{\frac{\frac{n - 1}{n} W + \frac{1}{n} B}{W}}
$$

Chains that agree give $\hat R$ close to 1. The firm's standard, for every quantity reported, is $\hat R$ below
1.01 and an effective sample size, below, of at least 400. Four short chains with tiny steps from
scattered starts on Kittiwake's posterior give 1.31.

**How much information is in it?** Successive draws are correlated, so $n$ draws are worth fewer independent ones.
With $\hat\rho_l$ the sample autocorrelation at lag $l$ (autocovariances divided by $n$),

$$
n_{\text{eff}} = \frac{n}{1 + 2\sum_{l=1}^{L} \hat\rho_l}
$$

summing while $\hat\rho_l$ stays positive. The Monte Carlo standard error of a posterior mean is the posterior standard
deviation over $\sqrt{n_{\text{eff}}}$ (B3.8 with dependent draws). A well-tuned chain of 18,000 draws on Kittiwake's
posterior is worth about 3,900; with steps a tenth of the posterior's width, 20,000 draws are worth about 40.

Diagnostics can show that a sampler has **not** converged; they can never prove that it has. A chain trapped in one of
two modes can look perfect on its own. The strongest evidence is agreement with an answer known another way, a closed
form or a grid, on a model close to the one that matters.

## Hamiltonian Monte Carlo, in outline

Random walks struggle in many dimensions and in awkward shapes. Sample the full hierarchy, all twenty $a_j$ with $\mu$
and $\tau$, and the posterior is a **funnel**: when $\tau$ is small the $a_j$ are squeezed together, when it is large
they spread out, and no single step size suits both. **Hamiltonian Monte Carlo** uses the gradient of $\log\pi$ to
simulate a particle gliding across the density, making long, directed proposals that are still accepted, and its
adaptive form (NUTS) underlies probabilistic programming tools such as Stan and PyMC. They are not installed here; the
diagnostics are the same.

## The caveat

MCMC trades an integral you cannot do for a simulation you must check. Every number from it needs its $\hat R$, its
effective sample size and its Monte Carlo error, and none of those says whether the model is right.
