# Maximum likelihood estimation

Ingrid Solberg's risk reports assume that the index's daily return is normal. Lesson B3.4 showed that a Student t,
fitted with `stats.t.fit`, matches the tails far better. Ingrid now wants what a better-looking table cannot give:
which model the data supports and by how much, how precisely each parameter is known, and evidence she can put in
front of the partners. All of it comes from one idea, the likelihood.

## Likelihood

A model gives a density $f(x; \theta)$ for one observation, with parameters $\theta$. If the $n$ observations are
independent, the density of the whole sample, read as a function of $\theta$ with the data held fixed, is the
**likelihood**:

$$
L(\theta) = \prod_{i=1}^{n} f(x_i; \theta), \qquad \log L(\theta) = \sum_{i=1}^{n} \log f(x_i; \theta)
$$

The **maximum likelihood estimate** (MLE) $\hat\theta$ is the parameter value under which the observed data are most
probable. Work with the log-likelihood: a product of 782 densities overflows or underflows, a sum does not, and the
maximum is in the same place. This module writes $\log L$, because $\ell_t$ already names a log return.

```python
from scipy import stats

loglik = stats.norm.logpdf(returns, mu, sigma).sum()      # log L at one value of (mu, sigma)
```

## Three likelihoods by hand

**Normal.** For $X \sim N(\mu, \sigma^2)$,

$$
\log L(\mu, \sigma) = -\frac{n}{2}\log(2\pi) - n\log\sigma - \frac{1}{2\sigma^2}\sum_{i=1}^{n}(x_i - \mu)^2
$$

Setting both partial derivatives (B2.5) to zero gives $\hat\mu = \bar x$ and
$\hat\sigma^2 = \frac{1}{n}\sum_{i}(x_i - \bar x)^2$. The MLE divides by $n$, not $n - 1$: it is the biased estimator
of B4.2. This lesson departs from the house rule of `ddof=1` here, and only here, because that is how the MLE is
defined; `np.std(x)` (numpy's default, `ddof=0`) computes it. On 782 days the two differ by a factor of 0.9994.

**Exponential, for waiting times.** The wait $T$ between rare, independent events has density
$f(t) = \lambda e^{-\lambda t}$ for $t \ge 0$, with rate $\lambda$ per day. Then
$\log L(\lambda) = n\log\lambda - \lambda\sum_i t_i$, whose derivative $n/\lambda - \sum_i t_i$ is zero at
$\hat\lambda = 1/\bar t$: the rate is one over the average wait.

**Student t.** The location-scale $t$ of B3.4 is $X = \text{loc} + \text{scale} \times T_\nu$, with three parameters
in scipy's order: degrees of freedom $\nu$, location and scale (`stats.t(df, loc, scale)`). Its log-likelihood has no
closed-form maximum, so maximise it numerically by minimising the negative log-likelihood (B2.6):

```python
import numpy as np
from scipy import optimize

def negloglik(p):                       # p = (loc, log scale, log df): positive scale and df for free
    return -stats.t.logpdf(x, np.exp(p[2]), p[0], np.exp(p[1])).sum()

res = optimize.minimize(negloglik, [np.median(x), np.log(x.std()), np.log(5.0)], method="Nelder-Mead",
                        options={"xatol": 1e-10, "fatol": 1e-10, "maxiter": 20_000})
```

Optimising over the logarithms of the scale and the degrees of freedom keeps them positive; bounds with `L-BFGS-B`
(B2.9) work as well. Check that the optimiser reached the peak: on the raw parameters, whose sizes run from
0.0002 to 3.7, a default `L-BFGS-B` run stops 2 log-likelihood units short of it. Cross-check with `stats.t.fit(x)`,
which maximises the same function. On the index, $\hat\nu = 3.69$, loc 0.000211, scale 0.00729,
and $\log L = 2515.46$ against the normal's 2457.44. The scale is not a standard deviation: a $t_\nu$ has standard
deviation $\text{scale}\sqrt{\nu / (\nu - 2)}$, here 0.0108 against the sample's 0.0104.

## How precisely: the observed information

A sharp peak in the log-likelihood pins a parameter down; a flat one does not. Curvature is the second derivative
(B2.3), and with several parameters the Hessian (B2.5). The **observed information** $\mathbf{I}(\hat\theta)$ is the
Hessian of $-\log L$ at the MLE, and in large samples

$$
\widehat{\operatorname{Var}}(\hat\theta) \approx \mathbf{I}(\hat\theta)^{-1}
$$

so each standard error is the square root of a diagonal entry of the **inverse**. For the exponential,
$-\frac{d^2}{d\lambda^2}\log L = n/\lambda^2$, so $\text{SE}(\hat\lambda) = \hat\lambda/\sqrt n$. For the normal,
$\text{SE}(\hat\mu) = \hat\sigma/\sqrt n$ (the standard error of B3.9) and $\text{SE}(\hat\sigma) = \hat\sigma/\sqrt{2n}$.
Where there is no formula, take the Hessian by central differences (B2.2), with steps of about $10^{-4}$ of each
parameter's size. For the index's $t$, $\text{SE}(\hat\nu) = 0.51$: the tail is clearly fat, but anything from about
2.7 to 4.7 degrees of freedom is consistent with three years. Inverting the whole matrix matters. The estimates of
$\nu$ and the scale are correlated (0.66), and one over the square root of the Hessian's own entry would give 0.39,
understating the uncertainty by a quarter.

## Comparing models

The normal is the limit of the $t$ as $\nu \to \infty$, so the $t$ always fits at least as well. The question is
whether its extra parameter earns its keep. With $k$ parameters and the maximised log-likelihood $\log \hat L$:

| Measure | Formula | Index: normal | Index: $t$ |
|---|---|---|---|
| log-likelihood | $\log \hat L$ | 2457.44 | 2515.46 |
| AIC | $2k - 2\log\hat L$ | -4910.88 | -5024.91 |
| BIC | $k\ln n - 2\log\hat L$ | -4901.55 | -5010.92 |

Lower AIC or BIC is better. BIC charges $\ln 782 = 6.66$ per parameter instead of 2, so it is harder to impress, and
the $t$ still wins by 109. Differences above 10 are conventionally treated as decisive.

For **nested** models, the **likelihood ratio** $\text{LR} = 2(\log\hat L_{\text{big}} - \log\hat L_{\text{small}})$
is approximately $\chi^2$ with as many degrees of freedom as restrictions, which gives a p-value, provided the
restricted value lies inside the parameter space. The Weibull, with shape $\kappa$ and scale $\eta$,

$$
f(t) = \frac{\kappa}{\eta}\left(\frac{t}{\eta}\right)^{\kappa - 1} e^{-(t/\eta)^\kappa}, \qquad t \ge 0
$$

(`stats.weibull_min(kappa, 0, eta)`) is an exponential when $\kappa = 1$, an interior point, so that test is valid.
With $\kappa < 1$, short waits are more common than a memoryless exponential allows. The normal, by contrast, is the
$t$ at $\nu = \infty$, the edge of the space, so for the index the $\chi^2_1$ p-value of $\text{LR} = 116$ is only
approximate. At 116 nothing depends on it; at 3 it would.

## The caveat

Every likelihood here assumes independent, identically distributed days. The index's days are neither: its regime
changes (calm, bull, bear, high volatility) and its volatility clusters, so part of the $t$'s fat tail is calm and
violent periods mixed together. Maximum likelihood finds the best member of the family you chose; it cannot tell you
that the family was right. And three years leave $\hat\nu$ uncertain by half a degree of freedom, which matters a
great deal for a one-in-a-thousand-day loss.
