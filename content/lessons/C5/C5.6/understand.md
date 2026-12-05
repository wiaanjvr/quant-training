# Robust optimisation

Naledi runs the firm's US equity sleeve, the 24 USD-listed shares (base currency USD, so no conversion), through an
optimiser every quarter. At each quarter end it re-estimates on the 252 daily returns ending that day: historical
means ×252, the sample covariance ×252, then the utility problem of C5.1 with $\delta = 4$, long-only, no share above
10%. There are eight quarter ends with a full year of data behind them, 2024-12-31 to 2026-09-30, and from each to
the next the recommendation moved by 0.80, 0.55, 0.40, 0.40, 0.40, 0.60 and 0.64.

**Turnover** between two recommendations is $\sum_i |w^{\text{new}}_i - w^{\text{old}}_i|$, a missing share counting as
zero. What is sold is what is bought, so the share of the portfolio **replaced** is half of it: on average 0.54, or 27%
of the sleeve every quarter. The companies did not change that much. The estimates did.

## The means are noise

The standard error of an annualised mean is the annual volatility over the square root of the years (B4.3), so on
one year of data it **is** the volatility: 18% to 45% for these shares. On 2026-09-30 the historical means ran from
$-27\%$ to $+51\%$. The optimiser fills its ten slots with whichever shares look best, and the differences that decide
the slots are a fraction of one standard error. C4.5 and C5.2 showed the symptom; this lesson treats it, in three ways:
change the inputs, change the problem, or average the answers.

## Remedy 1: shrink the inputs

**Means.** B4.11's normal prior, applied share by share. With prior mean $m_i$, prior standard deviation $\tau$ and
standard error $s_i$:

$$
\tilde\mu_i = B_i\, m_i + (1 - B_i)\,\hat\mu_i, \qquad B_i = \frac{s_i^2}{s_i^2 + \tau^2}
$$

The prior is the **equilibrium** return of C5.5, computed point in time at each quarter end (the 60-share market's
weights and covariance on that date, plus that day's USD 3M yield), in `equilibrium_quarterly.csv`; the committee's
$\tau$ is 0.02. With $s_i$ between 0.18 and 0.45, $B_i$ is at least 0.98: the data get between 0.2% and 1.2% of the
weight. That is not a defect of the method. It is the honest statement that a year of returns says almost nothing
about next year's expected return.

**Covariance.** Shrink towards the **constant-correlation** target, which keeps every variance and replaces every
correlation by the average pairwise correlation $\bar\rho$ (0.30 here):

$$
\boldsymbol\Sigma_\lambda = (1 - \lambda)\hat{\boldsymbol\Sigma} + \lambda\mathbf{F}, \qquad F_{ii} = \hat\Sigma_{ii}, \quad F_{ij} = \bar\rho\,\hat\sigma_i\hat\sigma_j
$$

At the committee's $\lambda = 0.5$ the condition number falls from 74 to 38 (B1.3). Ledoit and Wolf estimate $\lambda$
from the data; the firm fixes it. On its own it changes nothing here (mean turnover 0.55), because the means drive this
optimiser. With shrunk means as well, turnover falls to 0.19.

## Remedy 2: plan for the worst case

Robust optimisation keeps the estimates but asks for the portfolio whose utility is best in the **worst** case over an
**uncertainty set** of plausible $\boldsymbol\mu$:

- a **box**, $|\mu_i - \hat\mu_i| \le \kappa s_i$: for long-only weights the worst case is simply $(\hat{\boldsymbol\mu} - \kappa\mathbf{s})^\top\mathbf{w}$, a
  haircut of $\kappa$ standard errors on every mean;
- an **ellipsoid**, $\sum_i (\mu_i - \hat\mu_i)^2/s_i^2 \le \kappa^2$ (errors treated as independent): the worst case is
  $\hat{\boldsymbol\mu}^\top\mathbf{w} - \kappa\lVert \mathbf{s} \circ \mathbf{w}\rVert_2$, and the problem

$$
\max_{\mathbf w}\ \hat{\boldsymbol\mu}^\top\mathbf{w} - \kappa\lVert \mathbf{s} \circ \mathbf{w}\rVert_2 - \tfrac{\delta}{2}\mathbf{w}^\top\boldsymbol\Sigma\mathbf{w}
$$

is a second-order cone programme, still convex:

```python
w = cp.Variable(n)
objective = mu @ w - kappa * cp.norm(cp.multiply(se, w)) - delta / 2 * cp.quad_form(w, S)
cp.Problem(cp.Maximize(objective), [cp.sum(w) == 1, w >= 0, w <= 0.10]).solve()
```

At $\kappa = 2$ the September portfolio holds 16 shares instead of 11, but mean turnover only falls from 0.54 to 0.51.
The worst case punishes shares whose means are uncertain; it does not say which of two equally uncertain shares is
better, so the ranking among them is still decided by noise. (If the errors were correlated like the returns, the
penalty would depend on volatility alone, and the robust portfolio would be an ordinary one with a larger $\delta$.)

## Remedy 3: average the optimiser

**Resampled efficiency** (Michaud) treats the history as one draw of many. Resample the window's 252 days with
replacement (whole rows, B4.9), re-estimate, solve, and repeat $B$ times; the recommendation is the average of the $B$
solutions. Each resample crowns different winners, and the average gives each some weight: on these windows it holds
every one of the 24 shares. Its mean quarterly turnover is 0.37: the average is still the average of
answers to one noisy window, and it moves when the window moves. It also costs $B$ optimisations per date and draws
random numbers, so the function takes `rng` and a seed makes it reproducible (A3.13).

## Remedy 4: bounds

A tighter cap is the bluntest robust method. At 5% the optimiser fills twenty slots of 5% and turnover falls to 0.17,
but the cap, not the evidence, is now choosing the portfolio.

## Comparing the remedies on quarters they were not fitted to

| Method | Mean quarterly turnover | Share replaced |
|---|---|---|
| historical means (the firm's optimiser) | 0.54 | 27% |
| maximum Sharpe on historical means (C5.2, 10% cap) | 0.52 | 26% |
| shrunk covariance only | 0.55 | 27% |
| ellipsoid, $\kappa = 2$ | 0.51 | 26% |
| resampled, 20,000 resamples | 0.37 | 18% |
| shrunk means | 0.25 | 12% |
| shrunk means and covariance | 0.19 | 9% |
| hierarchical risk parity (C5.3; no means, no cap) | 0.22 | 11% |
| equal weight | 0 | 0% |

Each quarter's recommendation uses only the 252 returns up to its own date, so the turnover is measured out of sample:
it is how much the next, unseen quarter moved the answer. Equal weight never moves because it uses no estimates at
all, and HRP moves little because it uses only the covariance; neither uses the committee's views or respects the
10% cap (HRP put 13% in one share). Stability alone would choose equal weight, which is why it is not the only test.

## The caveat

Stability is not performance. A portfolio that holds still can be steadily wrong, and the shrunk portfolio is mostly
the committee's prior, an assumption like any other. Robust methods buy insensitivity to the inputs by giving up some
of what the inputs say; whether that is worth it is a judgement about how much the inputs know, and here the answer is:
very little.
