# Robust statistics

The overnight risk run switched twelve holdings to a new vendor's price feed (`prices_feed_with_gaps.csv`, 249
trading days to 30 October 2026). The next morning Amberley Mining (AMM) had an annualised volatility of 905%
instead of 35%, its average correlation with the other eleven had fallen from 0.35 to 0.02, and an equal-weighted
book of the twelve showed a volatility of 136% a year instead of 17%. Three prints caused all of it: on three
days the feed had a decimal point in the wrong place (AMM and SBT ten times too high, PNF ten times too low).
Each produced a daily return of about +900% and, the next day, about -90%. Ingrid Solberg's question is not only
"clean the feed" (lesson A3 taught that) but "why can six days out of 249 move every figure, and which estimates
would not have moved?"

## Influence and breakdown

Every estimator responds to each observation. The **influence** of an observation is how far the estimate moves
when that observation changes. For the mean, influence is unbounded: move one return far enough and the mean
follows it anywhere. The feed's mean daily return for AMM is 3.25%; on the clean prices it is -0.03%.

The **breakdown point** is the share of the data that can be replaced by arbitrary values before the estimate can
be carried arbitrarily far. The mean, the standard deviation, the covariance and the least-squares slope all have a
breakdown point of 0: a single bad value is enough. The median and the **median absolute deviation** of A3 have
50%, the most any estimator can have:

$$
\text{MAD}(x) = 1.4826 \times \operatorname{median}_i \left| x_i - \operatorname{median}(x) \right|
$$

The factor 1.4826 makes the MAD equal the standard deviation for normal data. For AMM, MAD-based volatility is 29.4%
on the feed and 29.2% on the clean prices: the bad prints barely register. But note that it is not 35%. Returns
have fat tails, and for fat-tailed data the MAD measures the spread of the bulk, which is smaller than the
standard deviation. A robust scale is a scale; it is not a drop-in volatility.

Winsorising and trimming (A3) are robust too, but they need a cut-off chosen in advance and they throw information
away abruptly at it.

## M-estimators and the Huber loss

The mean minimises $\sum_i (x_i - \mu)^2$, and the square is what gives a far-away point its pull. An
**M-estimator** minimises $\sum_i \rho\big((x_i - \mu)/s\big)$ for a loss $\rho$ that grows more slowly. The
**Huber loss** is quadratic near zero and linear beyond a threshold $k$:

$$
\rho_k(u) = \begin{cases} \tfrac{1}{2}u^2 & |u| \le k \\ k|u| - \tfrac{1}{2}k^2 & |u| > k \end{cases}
\qquad
\psi_k(u) = \rho_k'(u) = \max(-k, \min(k, u))
$$

The estimate solves $\sum_i \psi_k\big((x_i - \hat\mu)/s\big) = 0$: every observation pulls with a force that is
capped at $k$. With $k = 1.345$ the estimator keeps 95% of the mean's efficiency when the data really are normal,
and with the scale $s$ fixed at the MAD it inherits a 50% breakdown point. Huber with $k \to \infty$ is the mean;
with $k \to 0$ it is the median.

The standard algorithm is **iteratively reweighted least squares**: start at the median, give each observation the
weight $w_i = \min\big(1, k / |u_i|\big)$ with $u_i = (x_i - \mu)/s$, take the weighted mean, and repeat until it
stops moving.

```python
s = 1.4826 * np.median(np.abs(x - np.median(x)))
mu = np.median(x)
for _ in range(200):
    w = np.minimum(1.0, 1.345 * s / np.maximum(np.abs(x - mu), 1e-300))
    mu = np.sum(w * x) / np.sum(w)
```

The same idea fits a regression (B4.7): weight each day by its residual's $\psi$ and refit by weighted least squares.
Regressed on the index, SBT's beta is 8.78 by ordinary least squares on the feed, 1.10 on the clean prices, and 1.15
by Huber regression on the feed.

## Robust correlation

A correlation can be built from any robust scale. Standardise both series robustly to $u$ and $v$; then, because
$\operatorname{Var}(u + v) - \operatorname{Var}(u - v) = 4\operatorname{Cov}(u, v)$,

$$
\hat\rho = \frac{s(u+v)^2 - s(u-v)^2}{s(u+v)^2 + s(u-v)^2}
$$

with $s$ the MAD (the Gnanadesikan-Kettenring estimator). For AMM and Garrowby Bank it gives 0.36 on the feed and
0.36 on the clean prices; Pearson's gives 0.06 and 0.47. Spearman's rank correlation (B4.6) is robust as well: 0.40
and 0.39.

## Shrinkage: a different problem

Bad prints are one way to get a wrong covariance; too little data is another. Estimate the covariance of all 60
shares from the last 40 days and the matrix has rank 39: it is singular (B1.3), and an optimiser that inverts it will
find portfolios with apparently zero risk. Nothing is contaminated; there are simply more numbers to estimate (1,830)
than the data can pin down. **Shrinkage** (B4.11) pulls the noisy estimate towards a simple structured target. The
Ledoit-Wolf estimator shrinks the sample covariance $\mathbf{S}$ (on $n$, as their derivation uses: like the maximum-likelihood
$\hat\sigma$ of B5.1, an exception to the house rule of `ddof=1`) towards $m\mathbf{I}$, with $m = \operatorname{tr}(\mathbf{S})/p$ the average
variance:

$$
\hat{\boldsymbol\Sigma} = \hat\delta\, m\mathbf{I} + (1 - \hat\delta)\,\mathbf{S}, \qquad
\hat\delta = \frac{\min(\bar b^2, d^2)}{d^2}
$$

with $d^2 = \lVert \mathbf{S} - m\mathbf{I} \rVert^2 / p$, how far the sample covariance is from the target, and
$\bar b^2 = \frac{1}{n^2 p} \sum_{t=1}^{n} \lVert \mathbf{x}_t\mathbf{x}_t^\top - \mathbf{S} \rVert^2$, how noisy it is,
where $\mathbf{x}_t$ is day $t$'s demeaned returns and $\lVert \mathbf{A} \rVert^2 = \sum_{ij} a_{ij}^2$. On 40 days
$\hat\delta = 0.43$ and the condition number falls from about $10^{18}$ to 20. On all 781 days $\hat\delta = 0.03$:
with enough data, the estimate is left almost alone.

| Problem | Symptom | Remedy |
|---|---|---|
| a few bad values | one figure moves wildly | robust estimators (median, MAD, Huber) |
| too few observations for the dimension | singular or ill-conditioned matrix | shrinkage (Ledoit-Wolf) |

Ledoit-Wolf is not robust: one fat finger still destroys it. Robust estimators are not shrinkage: they do not fix
a covariance estimated from 40 days.

## The caveat

A robust estimator treats extreme days as suspect. In a price feed most of them are errors; in returns, many are
real. On the clean prices, Pearson's correlation of AMM and Garrowby Bank is 0.47 and the robust one 0.36,
because the largest days were days when the two moved together. Down-weight those and you understate exactly the
joint crashes a risk manager exists to measure. Use robust estimators to find and survive bad data; then decide,
day by day, whether the extremes were errors or the market.
