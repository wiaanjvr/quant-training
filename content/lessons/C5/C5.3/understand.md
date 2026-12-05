# Equal weighting and risk parity

Ingrid Solberg runs the firm's risk reports, and one of them annoys her. A 60/40 portfolio of world equities (MWEI)
and US Treasuries (SGBE), base currency USD, puts 60% of its **capital** in equities, but how much of its **risk**?
Her question: what would a portfolio look like if each asset class carried an equal share of the risk instead? Nothing
in this lesson uses an expected return; C5.2 showed why that can be a virtue.

## Equal weight: the benchmark with no estimates

$w_i = 1/n$ uses no inputs at all, so it cannot be wrong about them. Studies of optimised portfolios out of sample
(DeMiguel, Garlappi and Uppal, 2009) found that few beat it reliably once estimation error is counted. Any method that
uses estimates should be compared with it on data it did not see.

## Risk contributions

Portfolio volatility $\sigma_p = \sqrt{\mathbf{w}^\top\boldsymbol\Sigma\mathbf{w}}$ is homogeneous of degree one in the weights:
double every weight and it doubles. Euler's theorem then splits it exactly into contributions. With the partial
derivative of B2.5,

$$
\text{MRC}_i = \frac{\partial\sigma_p}{\partial w_i} = \frac{(\boldsymbol\Sigma\mathbf{w})_i}{\sigma_p}, \qquad
\text{RC}_i = w_i\,\text{MRC}_i, \qquad \sum_i \text{RC}_i = \sigma_p
$$

The **marginal** contribution says how fast volatility rises per unit of extra weight; the **total** contribution
$\text{RC}_i$ is the holding's slice of the volatility, and its **share** $\text{RC}_i/\sigma_p$ is B1.4's share of
variance. For the 60/40:

| | Capital | Risk share |
|---|---|---|
| MWEI | 60% | 105.6% |
| SGBE | 40% | $-5.6\%$ |

Equities carry more than all of the risk. SGBE's share is negative because over these three years Treasuries fell
when equities rose (correlation $-0.45$): adding a little more SGBE would *lower* the portfolio's volatility of
9.29%. A negative contribution is a hedge, not an error.

## Inverse volatility and equal risk contribution

The simplest fix weights each asset by $1/\sigma_i$. For **two** assets that equalises risk exactly, whatever the
correlation: for the 60/40's two funds it gives 21.0% MWEI and 79.0% SGBE. With three or more assets it does so only
if every pairwise correlation is equal. For MWEI, SGBE and gold (KGLD) it gives 17.0%, 63.9% and 19.0%, and risk
shares of 20%, 32% and 48%: gold, which moves with nothing, carries the most.

**Equal risk contribution** (ERC, or risk parity) asks for the long-only, fully invested weights whose shares are all
$1/n$. For a positive-definite $\boldsymbol\Sigma$ there is exactly one. Two ways to find it:

- **Root finding.** Solve $w_i(\boldsymbol\Sigma\mathbf{w})_i = \sigma_p^2/n$ for every $i$ with $\sum_i w_i = 1$, for example
  with `scipy.optimize.root` or `least_squares` from the inverse-volatility start.
- **Optimisation.** Minimise the strictly convex $\tfrac12\mathbf{y}^\top\boldsymbol\Sigma\mathbf{y} - \frac1n\sum_i\ln y_i$
  over $\mathbf{y} > 0$ and set $\mathbf{w} = \mathbf{y}/\mathbf{1}^\top\mathbf{y}$ (Spinu, 2013). Its gradient is zero
  exactly when $y_i(\boldsymbol\Sigma\mathbf{y})_i = 1/n$ for every $i$, which is equal risk.

```python
from scipy.optimize import minimize
n = len(S)
res = minimize(lambda y: 0.5 * y @ S @ y - np.log(y).sum() / n, np.ones(n),
               jac=lambda y: S @ y - 1 / (n * y), bounds=[(1e-12, None)] * n, method="L-BFGS-B",
               options={"ftol": 1e-15, "gtol": 1e-12})
w = res.x / res.x.sum()
```

Either way, **check the answer by the contributions themselves**: every share within about 1e-6 of $1/n$. For the three
asset classes ERC is 19.0% MWEI, 65.4% SGBE and 15.6% KGLD, at 3.75% volatility. A **risk budget** generalises it:
shares equal to chosen targets $b_i$ (the same convex problem with $b_i$ in place of $1/n$).

## Hierarchical risk parity

With sixty shares, $\boldsymbol\Sigma$ has 1,830 distinct entries estimated from a few hundred days, and any method that
inverts it amplifies their errors. **Hierarchical risk parity** (HRP; López de Prado, 2016) inverts nothing:

1. turn correlations into distances, $d_{ij} = \sqrt{(1 - \rho_{ij})/2}$, and cluster the assets (single linkage);
2. order them so that similar assets sit together (the dendrogram's leaf order);
3. split the ordered list in half, again and again; at each split, give the two halves weights in inverse proportion
   to their variances, each half's variance measured with inverse-variance weights inside it.

The firm fixes every detail so that results reproduce: `scipy.cluster.hierarchy.linkage` on the **condensed** distance
vector (`squareform(d, checks=False)`) with `method="single"`, `leaves_list` for the order, splits at `len // 2`.
(A square matrix passed to `linkage` is read as a table of observations, a different and common mistake.)

## The caveat

Risk parity spreads risk, not return: on these funds it holds two-thirds in Treasuries and expects whatever they
earn. And its weights are only as good as the covariance matrix. On the 163 stress days of C4.3 (bear and
high-volatility regimes), equities became far more volatile than bonds, and the ERC portfolio built on the whole period
took 51% of its risk from equities. Equal risk in an average year is not equal risk in a bad one.
