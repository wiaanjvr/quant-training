# Briefing: the tail model

**From:** Ingrid Solberg, Head of Risk
**For:** the Quant Lab
**Purpose:** a joint tail model for the equity book, defensible to the partners

## The problem

The firm's risk figures for the equity book come from a normal model with one covariance matrix. This module has
shown, one piece at a time, why that understates the losses that matter: the sleeves' tails are fat (B5.8), they fall
together in a crisis more often than a Gaussian dependence allows (B5.9), and three years cannot pin either down
precisely. I want the pieces put together into one model, with its precision stated, and then tested on a market it
has never seen. If it fails that test, I want the failure measured and written down.

## The book

Five sector sleeves, each the equal-weighted average of its sector's six daily simple returns in `prices.csv`, in
their listing currencies (currency effects are outside this model):

| Sleeve | Weight |
|---|---|
| Financials | 0.25 |
| Technology | 0.25 |
| Energy | 0.20 |
| Real Estate | 0.15 |
| Utilities | 0.15 |

The book's daily return is the weighted sum of the sleeves' returns (weights held constant, rebalanced daily, gross
of costs). Losses are $X = -r$.

## The committee's conventions

These are fixed so that every model the firm builds can be compared with every other; everything else is yours to
design.

- **Tails.** For each sleeve, the lower 10% of its daily returns is modelled by a generalised Pareto distribution
  fitted by maximum likelihood to the losses above the 90% quantile of losses (exceedances strictly above it). Below
  that, the sleeve's own empirical distribution (`np.quantile`) is used.
- **Dependence.** A Student t copula with the correlation matrix from Kendall's tau, $\sin(\pi\tau/2)$, repaired as in
  B1.6 if it is not positive definite, and $\nu$ chosen by maximum likelihood on the pseudo-observations (ranks over
  $n + 1$).
- **Risk figures.** One-day 99% value at risk (minus the 1% quantile of the book's return) and expected shortfall
  (the average loss beyond it), from at least 200,000 simulated days, each reported with its Monte Carlo standard
  error.
- **Rare losses.** The probability of a one-day loss worse than 5%, estimated with a variance-reduction method of your
  choice that is at least four times as efficient as plain sampling at the same number of draws.
- **Validation.** The model is fitted once, on `prices.csv`. Its 99% value at risk is then tested, unchanged, on the
  `bear` environment (`bear_prices.parquet`), a market it has never seen, by counting the days the book's loss
  exceeds it and applying Kupiec's test (below).

## Kupiec's test

If a 99% value at risk is right, each day breaches it with probability $p = 0.01$, independently. With $x$ breaches in
$n$ days and $\hat p = x/n$, the likelihood ratio

$$
\text{LR} = -2\left[(n - x)\log(1 - p) + x\log p - (n - x)\log(1 - \hat p) - x\log \hat p\right]
$$

is approximately $\chi^2_1$ under that hypothesis (with $x \log \hat p = 0$ when $x = 0$). It is B5.1's
likelihood-ratio test applied to a breach count. Too many breaches means the model understates risk; too few, that
it overstates it. If every day breaches, $(n - x)\log(1 - \hat p)$ is also zero by its limiting value.

## Constraints

- numpy, pandas and scipy only. Every function that draws takes `rng` last and draws only from it. Simulated figures
  come from `np.random.default_rng(20261201)`, one fresh generator per figure.
- Three parts, each building on the last: the tails, with tests that pin the tail quantile down; the joint model and
  its simulation; the out-of-sample test and the report. Each starter carries the reference code of the parts before
  it.

## What I will say, and what I will not

A value at risk is not a worst case, and a model fitted to three years describes three years. I will report the
figures with their precision and with the result of the out-of-sample test, whatever it is. I will not present the
model as a forecast of losses, and I will not quote a precise figure for an event the data cannot reach without the
range around it.
