# Covariance and correlation matrices

The flagship balanced portfolio holds four funds: 40% in the Meridian World Equity Index ETF (MWEI), 15% in
Halberd Active Equity (HAEF), 35% in the Stonebridge US Government Bond ETF (SGBE) and 10% in Kestrel
Physical Gold (KGLD). Each fund's own volatility is easy to measure. Weighting and adding them gives 12.4% a
year, and Ingrid's instinct that this is too high is right: the sum ignores how the funds move **together**.

As in B1.1, vectors are 1-D NumPy arrays of shape `(n,)`, so `w @ Sigma @ w` is the number
$\mathbf{w}^\top\boldsymbol{\Sigma}\mathbf{w}$, and $\mathbf{X}$ is the $T \times n$ returns matrix, one row per day.

## Covariance between two assets

The sample covariance of two return series measures whether they tend to be above their means on the same
days:

$$
\hat{\sigma}_{jk} = \frac{1}{T - 1} \sum_{t=1}^{T} (x_{tj} - \bar{x}_j)(x_{tk} - \bar{x}_k)
$$

where $x_{tj}$ is asset $j$'s return on day $t$ and $\bar{x}_j$ its mean. Positive means they move together,
negative that one tends to rise when the other falls. The covariance of a series with itself is its variance,
$\hat{\sigma}_{jj} = \hat{\sigma}_j^2$. Dividing by $T - 1$ rather than $T$ is the sample convention, `ddof=1`,
which this firm uses throughout.

## The covariance matrix

Collect every pair into an $n \times n$ matrix. With the returns matrix $\mathbf{X}$ ($T \times n$, one row per day)
and $\bar{\mathbf{X}}$ the $T \times n$ matrix whose every row is the vector of column means,

$$
\hat{\boldsymbol{\Sigma}} = \frac{1}{T - 1}\,(\mathbf{X} - \bar{\mathbf{X}})^\top(\mathbf{X} - \bar{\mathbf{X}})
$$

This is B1.2's shape reasoning at work: $(n \times T)(T \times n)$ sums away the days and leaves one entry per
pair of assets. Entry $(j, k)$ is $\hat{\sigma}_{jk}$, the diagonal holds the variances, and the matrix is
symmetric because it is a matrix times its own transpose.

```python
centred = X - X.mean(axis=0)                     # demeaned returns: broadcasting a (n,) row of means
Sigma = centred.T @ centred / (len(X) - 1)       # (n, n)
np.cov(X, rowvar=False)                # the same; np.cov's default ddof is already 1
returns.cov()                          # the same, from a pandas DataFrame
```

Two traps. `np.cov` treats **rows** as variables unless told `rowvar=False`, and on a days-by-assets matrix it
silently returns a $T \times T$ matrix. And `np.var` and `np.std` default to `ddof=0`, unlike pandas and
`np.cov`: pass `ddof=1`.

## The correlation matrix

Covariances carry the units of both assets, so a big covariance may only mean two volatile assets.
Dividing each one by the two volatilities gives the **correlation**, between $-1$ and $1$:
$\rho_{jk} = \hat{\sigma}_{jk} / (\hat{\sigma}_j \hat{\sigma}_k)$. In matrix form, with
$\mathbf{D} = \operatorname{diag}(\hat{\sigma}_1, \ldots, \hat{\sigma}_n)$,

$$
\mathbf{C} = \mathbf{D}^{-1}\hat{\boldsymbol{\Sigma}}\mathbf{D}^{-1}, \qquad \hat{\boldsymbol{\Sigma}} = \mathbf{D}\mathbf{C}\mathbf{D}
$$

$\mathbf{D}^{-1}$ on the left divides row $j$ by $\hat{\sigma}_j$, and on the right divides column $k$ by
$\hat{\sigma}_k$. In NumPy that is broadcasting, `Sigma / np.outer(s, s)`, not a matrix inverse. The
diagonal of $\mathbf{C}$ is all ones. Correlation is also the covariance of **standardised** returns, each
column demeaned and divided by its volatility. For the four funds, the two equity funds correlate at 0.97,
the bond fund at about $-0.45$ with both, and gold only weakly with anything, between $-0.16$ and $0.07$.

## Portfolio variance is a quadratic form

A portfolio's daily return is $\mathbf{X}\mathbf{w}$ (B1.1). Its demeaned values are $(\mathbf{X} - \bar{\mathbf{X}})\mathbf{w}$,
so its sample variance is

$$
\sigma_p^2 = \frac{1}{T-1}\mathbf{w}^\top(\mathbf{X} - \bar{\mathbf{X}})^\top(\mathbf{X} - \bar{\mathbf{X}})\mathbf{w}
= \mathbf{w}^\top\hat{\boldsymbol{\Sigma}}\mathbf{w} = \sum_{i=1}^{n}\sum_{j=1}^{n} w_i w_j \hat{\sigma}_{ij}
$$

An expression $\mathbf{w}^\top\mathbf{A}\mathbf{w}$ is a **quadratic form**: every pair of weights multiplied by the
matching entry. For two assets it is the familiar
$w_1^2\sigma_1^2 + w_2^2\sigma_2^2 + 2w_1w_2\rho\sigma_1\sigma_2$. It is not an approximation: it equals the
sample variance of the portfolio's own return series, to rounding. Annualise as A3 taught:
$\sigma_p\sqrt{252}$, variance times 252.

When every correlation is $+1$, the quadratic form collapses to $(\sum_i w_i\sigma_i)^2$, the sum Dev
computed. Every correlation below one shrinks a cross term, and a negative one subtracts. That is why the
weighted sum overstates the risk of a portfolio with no short positions, and why the bond fund, with low
volatility *and* negative correlation, does more than its weight suggests. For the flagship portfolio the
quadratic form gives 8.6% a year, against 12.4% from the sum.

Each holding's share of the variance is $w_i(\hat{\boldsymbol{\Sigma}}\mathbf{w})_i / \sigma_p^2$: these shares add up to one,
because $\sum_i w_i(\hat{\boldsymbol{\Sigma}}\mathbf{w})_i = \mathbf{w}^\top\hat{\boldsymbol{\Sigma}}\mathbf{w}$, and a holding that moves
against the rest has a negative share.

## What a professional adds

$\hat{\boldsymbol{\Sigma}}$ is an estimate from one history. The three years here include calm spells and a
high-volatility regime, and the same portfolio ran at under 6% a year in one and over 19% in the other.
Correlations are least stable exactly when they matter: in a sell-off, assets that usually diversify each
other can fall together. And two near-copies, MWEI and the open-ended MWEF tracking the same index, correlate
at 1.000, which makes a covariance matrix containing both nearly singular (B1.3).
