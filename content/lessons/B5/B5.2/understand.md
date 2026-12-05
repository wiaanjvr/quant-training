# Monte Carlo methods

Every night the firm's scenario run simulates a million one-day returns for each portfolio and counts how often the
loss is worse than a threshold. For Ingrid's balanced sleeve (four US dollar funds: 40% MWEI, 15% HAEF, 35% SGBE,
10% KGLD) the threshold is a 1.25% loss, a one-in-a-hundred day, and a million paths pin its probability down to
about 1% of itself. Ingrid wants the same precision from a tenth of the computation. Lesson B3.8 showed that the
error of a plain simulation falls only like $1/\sqrt n$; this lesson is about the other lever, the variance of each
draw.

## Designing the experiment

A Monte Carlo experiment has an **estimand** (the number wanted, here $p = P(\text{loss} \ge 1.25\%)$), an
**estimator** (an average of something computed on each draw), a sample size, a seed, and a standard error reported
with the answer. For an average of $n$ independent draws $Y_i$ with standard deviation $\sigma_Y$,
$\text{SE} = \sigma_Y / \sqrt n$, so the paths needed for a target standard error $e$ are $n = \sigma_Y^2 / e^2$.
To compare designs, compare the variance per draw at equal cost: a design whose draws have a tenth of the variance
needs a tenth of the paths. For an indicator, $\sigma_Y^2 = p(1 - p)$: at $p = 0.0094$, a million paths give
$\text{SE} = 9.7 \times 10^{-5}$.

## Antithetic variates

If a payoff is computed from a standard normal $Z$, then $-Z$ is an equally valid draw. Pair them and average:

$$
\hat\mu_{\text{anti}} = \frac{1}{n}\sum_{i=1}^{n} \frac{f(Z_i) + f(-Z_i)}{2},
\qquad \operatorname{Var}\!\left(\frac{f(Z) + f(-Z)}{2}\right) = \frac{\operatorname{Var}(f(Z))}{2}(1 + \rho)
$$

with $\rho = \operatorname{Corr}(f(Z), f(-Z))$. A payoff that rises with $Z$ makes $\rho$ negative and the pair's
average steadier. The standard error comes from the $n$ **pair averages**, which are independent; the $2n$ values
are not, because each is tied to its partner. For a symmetric payoff such as $Z^2$, $\rho = 1$, and the second half of
the work is wasted.

Camille's upside note pays $\max(G - 1, 0)$, with the one-year growth factor $G = e^{0.05 + 0.18 Z}$. Its exact value
is 0.11333. At equal numbers of payoff evaluations, antithetic pairs cut the variance by a factor of 2.4.

## Control variates

Suppose a quantity $G$, computed from the same draws, has a known mean $\mathbb{E}[G]$. Then

$$
\hat\mu_{\text{cv}} = \frac{1}{n}\sum_{i=1}^{n} \left( Y_i - \gamma\,(G_i - \mathbb{E}[G]) \right)
$$

is still unbiased for any $\gamma$, and its variance is smallest at
$\gamma^\star = \operatorname{Cov}(Y, G) / \operatorname{Var}(G)$, where it is $(1 - \rho_{YG}^2)\operatorname{Var}(Y)$.
Estimate $\gamma$ from the same draws (the slope of $Y$ on $G$) and take the standard error from the sample standard
deviation of the adjusted values. For the note, $G$ itself has mean $e^{0.05 + 0.18^2/2}$ and a correlation of 0.94
with the payoff: the variance falls by a factor of 8.0. The sign matters: subtract $\gamma(G - \mathbb{E}[G])$, so that
a draw with a high $G$ and therefore a high payoff is pulled down.

## Correlated scenarios

A day for the four funds is a draw from $N(\boldsymbol\mu, \boldsymbol\Sigma)$, with $\boldsymbol\Sigma$ the sample
covariance (`ddof=1`) of their daily simple returns. As in B1.6, factor $\boldsymbol\Sigma = \mathbf{L}\mathbf{L}^\top$
and turn independent standard normals into correlated returns:

```python
L = np.linalg.cholesky(cov)
z = rng.standard_normal((n, 4))
scenarios = mean + z @ L.T                   # each row has covariance L L' = cov
```

## Importance sampling for rare events

Most plain paths land nowhere near a 1-in-100 loss, so most of the work says nothing about it. **Importance
sampling** draws from a different density $g$ that visits the tail often, and corrects each draw with a weight:

$$
p = \mathbb{E}_f[\mathbf{1}_A] = \mathbb{E}_g\!\left[\mathbf{1}_A\, \omega\right], \qquad \omega(\mathbf{z}) = \frac{f(\mathbf{z})}{g(\mathbf{z})}
$$

Shift the standard normals by a vector $\boldsymbol\delta$: draw $\mathbf{Z} \sim N(\boldsymbol\delta, \mathbf{I})$, and
the weight is $\omega(\mathbf{z}) = \exp(-\boldsymbol\delta \cdot \mathbf{z} + \tfrac12 \lVert\boldsymbol\delta\rVert^2)$.
The estimate is the average of $\mathbf{1}_A\,\omega$, and its standard error is their sample standard deviation over
$\sqrt n$. Where to shift? The portfolio return is $\mathbf{w}^\top\boldsymbol\mu + \mathbf{z}\cdot\mathbf{a}$ with
$\mathbf{a} = \mathbf{L}^\top\mathbf{w}$, so the loss region is a half-space, and its most likely point is the natural
target. For the balanced sleeve that shift cuts the variance per path by a factor of 39: 100,000 shifted paths give a
standard error of $4.9 \times 10^{-5}$, better than a million plain ones. Overshoot and it backfires: twice that shift
gives a factor of 2.7, three times makes it far worse than plain sampling, because a few draws carry enormous weights.
Any variable you draw can be shifted this way; the weight is the product of each variable's density ratio.

```python
z = rng.standard_normal((n, 4)) + delta
hit = (mean + z @ L.T) @ weights <= -loss
values = hit * np.exp(-z @ delta + delta @ delta / 2)
estimate, se = values.mean(), values.std(ddof=1) / np.sqrt(n)
```

## The caveat

Variance reduction makes the simulation agree with its model more cheaply; it does nothing about the model. The
normal model says the sleeve loses 1.25% one day in 106. The past three years did it on 1.7% of days, one in 60,
because returns have fat tails (B5.1). And an importance sampler with a poor shift can report a confident standard
error that is itself wrong, because its weights are heavy-tailed: check it against plain runs before trusting it.
