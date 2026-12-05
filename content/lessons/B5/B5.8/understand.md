# Extreme value theory

A client of Ingrid Solberg's has asked a fair question: what does a one-in-fifty-year loss look like? On a daily
scale, one day in fifty years of 252 trading days is the quantile at $q = 1 - 1/12{,}600 = 0.99992$. The firm holds
782 days of the index. The worst of them, 26 November 2025, was a loss of 5.72%, and that day is roughly a
one-in-three-years event by construction. Anything beyond it is extrapolation. The empirical quantile cannot go
there, a kernel density estimate (B5.6) has nothing to say, and the normal model of B3.4 answers 3.9%, less than the
worst day already seen. Extreme value theory is the honest way to extrapolate, and part of its honesty is telling you
how little three years can support.

Throughout, write a day's **loss** as $X = -r$, the negative of the simple return, so that large losses are large
positive numbers.

## Two limit theorems for the tail

The Central Limit Theorem (B3.9) says what sums look like. Extreme value theory says what extremes look like, and it
too has a universal answer.

**Block maxima.** Split the days into blocks (months, years) and keep each block's largest loss. Whatever the daily
distribution (within very wide conditions), suitably scaled block maxima follow a **generalised extreme value**
(GEV) distribution:

$$
H(z) = \exp\!\left\{-\left[1 + \xi\,\frac{z - \mu_H}{\sigma_H}\right]^{-1/\xi}\right\}
$$

with location $\mu_H$, scale $\sigma_H > 0$ and **shape** $\xi$ (subscripts keep them apart from a mean and a standard deviation). The shape is the tail: $\xi > 0$ is a fat, power-law tail
(Student t, real returns), $\xi = 0$ a thin exponential tail (the normal), $\xi < 0$ a tail with a finite end point.

**Peaks over threshold.** Choose a high threshold $u$ and keep every exceedance $Y = X - u$ of the days with
$X > u$. For a high enough $u$, exceedances follow a **generalised Pareto distribution** (GPD) with the *same* shape
$\xi$ and a scale $\sigma_u$ that depends on the threshold:

$$
G(y) = 1 - \left(1 + \frac{\xi y}{\sigma_u}\right)^{-1/\xi}, \qquad y > 0
$$

Peaks over threshold uses every large loss, not only one per block, so it wastes less of a short history. For a
$t_\nu$ distribution, $\xi = 1/\nu$; more generally a distribution with $\xi > 0$ has finite moments only of order
below $1/\xi$.

**scipy's sign trap.** `stats.genpareto(c, 0, sigma)` uses $c = \xi$. `stats.genextreme(c, mu, sigma)` uses
$c = -\xi$, the opposite sign. A GEV fit that reports `c = -0.17` describes a *fat* tail with $\xi = 0.17$. Convert
once, name it, and check it against a value you can compute by hand.

## Fitting by maximum likelihood

The GPD log-likelihood of $N_u$ exceedances $y_1, \dots, y_{N_u}$ (B5.1's $\log L$) is

$$
\log L(\xi, \sigma_u) = -N_u \log\sigma_u - \left(1 + \frac{1}{\xi}\right)\sum_{i=1}^{N_u} \log\!\left(1 + \frac{\xi y_i}{\sigma_u}\right)
$$

defined where every $1 + \xi y_i/\sigma_u > 0$ (return $+\infty$ for the negative log-likelihood elsewhere). Maximise it
numerically, start from `stats.genpareto.fit(y, floc=0)`, and take standard errors from the inverse of the observed
information, exactly as in B5.1. For the index at the 95% threshold ($u = 1.68\%$, 40 exceedances):
$\hat\xi = 0.195$ with standard error 0.176, and $\hat\sigma_u = 0.00584$. A shape of 0.2 means roughly a $t_5$ tail;
but with that standard error, anything from a thin tail to a very fat one is consistent with the data.

## From the fit to risk figures

With $n$ days of which $N_u$ exceed $u$, the tail beyond $u$ is $P(X > u + y) \approx \frac{N_u}{n}\,(1 - G(y))$.
Inverting gives the loss exceeded with probability $1 - q$, the value at risk:

$$
\text{VaR}_q = u + \frac{\hat\sigma_u}{\hat\xi}\left[\left(\frac{n}{N_u}(1 - q)\right)^{-\hat\xi} - 1\right],
\qquad
\text{ES}_q = \frac{\text{VaR}_q + \hat\sigma_u - \hat\xi u}{1 - \hat\xi}
$$

The expected shortfall $\text{ES}_q$ is the average loss on the days beyond $\text{VaR}_q$, finite only when
$\hat\xi < 1$. At the 95% threshold, the 99% VaR is 2.80% (the empirical quantile is 2.65%), and the one-in-fifty-year
loss is 9.25%, with an expected shortfall beyond it of 11.8%.

At $\xi = 0$ the GPD is its exponential limit. The value-at-risk formula is
$u - \sigma\log\!\big((n/N_u)(1-q)\big)$ and its expected shortfall is VaR plus $\sigma$. Code should use these
limits rather than divide by zero. When $\xi \ge 1$, expected shortfall is infinite.

## Choosing the threshold, and how few points there are

Too low a threshold and the GPD approximation is poor (bias); too high and there are too few exceedances (variance).
Two diagnostics help: the **mean excess** $e(u) = \mathbb{E}[X - u \mid X > u]$, which is linear in $u$ with slope
$\xi/(1 - \xi)$ when the GPD fits, and the stability of $\hat\xi$ as $u$ moves. On the index:

| Threshold | $u$ | $N_u$ | $\hat\xi$ (SE) | one-in-fifty-year loss |
|---|---|---|---|---|
| 90% | 1.02% | 79 | $-0.01$ (0.09) | 6.99% |
| 95% | 1.68% | 40 | 0.19 (0.18) | 9.25% |
| 97.5% | 2.11% | 20 | 0.31 (0.27) | 11.13% |

Each answer is defensible and they disagree by more than half. Resampling the 40 exceedances (B4.9) and refitting
gives a 90% interval of about 4.7% to 19% for the 95% threshold's figure, and that interval still assumes the
threshold was right and the days independent.

Block maxima keep only one loss a month. Fitted properly, the 36 monthly maxima give $\hat\xi = 0.17$ (standard error
0.13) and a fifty-year return level (the monthly worst day exceeded once in 600 months) of 9.7%, close to the
peaks-over-threshold figure. Fitted carelessly they give nonsense: `stats.genextreme.fit` with its defaults stops at
$c = -0.76$, a shape of 0.76 and a fifty-year level of 168%, a loss no long-only portfolio can suffer, at a $\log L$
5.9 below the maximum. scipy's fit is a starting point: polish it with a tight optimiser, compare $\log L$, and treat
an impossible answer as a failed fit, not a fact about the market.

## The caveat

Extreme value theory is the right tool and three years is the wrong amount of data. Exceedances cluster (B3.4: two
of the three worst days fell a week apart), which breaks the independence the likelihood assumes, and three years
contain one bear market. A one-in-fifty-year figure from them should be reported as a range with its threshold, and
with the plain statement that the data cannot pin it down. Sometimes the honest answer to the client is "we cannot
estimate that from what we have", followed by a stress scenario instead.
