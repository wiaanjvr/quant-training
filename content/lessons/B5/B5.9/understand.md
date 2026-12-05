# Copulas

Ingrid's risk model treats the firm's financials sleeve and its property sleeve (each an equal-weighted basket of
the sector's six shares, daily simple returns in their listing currencies) as loosely related: a correlation of
0.46 over three years. Split the days by market regime and the story changes. In calm markets the correlation is
0.25; in the bear market 0.47; in the high-volatility spells 0.74. Banks and landlords live on the same credit, and
when it tightens they fall together. On 12 days in three years both sleeves had one of their worst 5% of days at
once, every one of them in a bear or high-volatility spell. One correlation number cannot say "loosely related on
ordinary days, tightly bound in a crisis". A copula can.

(Ingrid's real worry is the equity and credit sleeves; the firm's daily market data has no credit series, so the
lesson uses the two sleeves whose joint fall is the classic credit-crisis pattern.)

## Marginals and dependence, separately

Any joint distribution of $X_1$ and $X_2$ with continuous cdfs $F_1$ and $F_2$ can be written as

$$
P(X_1 \le x_1, X_2 \le x_2) = C\big(F_1(x_1), F_2(x_2)\big)
$$

for a unique function $C$, the **copula** (Sklar's theorem). Transform each variable by its own cdf,
$U_j = F_j(X_j)$, and each $U_j$ is uniform on $(0, 1)$; the copula is the joint distribution of the $U$s. Everything
about the shape of each sleeve's returns lives in its marginal; everything about how the two move together lives in
$C$, unchanged by any rescaling or monotone transformation of either variable.

From data, estimate $U$ by **pseudo-observations**: each return's rank among its own sleeve's returns divided by
$n + 1$ (not $n$, so that no value is exactly 1).

```python
u = returns.rank().to_numpy() / (len(returns) + 1)      # (n, d) array of values in (0, 1)
```

## Two elliptical copulas

The **Gaussian copula** is the dependence of a multivariate normal with correlation matrix $\mathbf{R}$:
$C(u_1, u_2) = \Phi_{\mathbf{R}}\big(\Phi^{-1}(u_1), \Phi^{-1}(u_2)\big)$. The **Student t copula** is the
dependence of a multivariate $t$ with $\nu$ degrees of freedom. Both are fitted the same way: rank correlation
survives any monotone transformation, so estimate Kendall's $\tau$ (B4.6) and convert it,

$$
\rho = \sin\!\left(\frac{\pi}{2}\,\tau\right)
$$

a relation that holds for both copulas. (Spearman's rank correlation has its own conversion, valid for the Gaussian
only.) For the two sleeves $\hat\tau = 0.243$ and $\hat\rho = 0.373$, below the Pearson 0.46 because Pearson's is
pulled up by the large crisis days. The t copula's $\nu$ is then fitted by maximum likelihood on the
pseudo-observations, with the copula density: the multivariate $t$ density at $x_j = t_\nu^{-1}(u_j)$ divided by
the product of the univariate $t_\nu$ densities. For the sleeves $\hat\nu = 4.1$, and the t copula's log-likelihood
beats the Gaussian's by 12.8 for one extra parameter.

## Tail dependence

The **lower tail dependence** is the chance that one variable is in its extreme lower tail given that the other is:

$$
\lambda_L = \lim_{q \to 0} P(U_2 \le q \mid U_1 \le q)
$$

For the Gaussian copula $\lambda_L = 0$ whatever the correlation: joint crashes become *relatively* rarer the further
into the tail you look. For the t copula

$$
\lambda_L = 2\, t_{\nu + 1}\!\left(-\sqrt{\frac{(\nu + 1)(1 - \rho)}{1 + \rho}}\right)
$$

which is 0.19 for the sleeves: however extreme the day, about one time in five the other sleeve is just as extreme.

| Both sleeves in their worst... | Data | Gaussian copula | t copula ($\nu = 4.1$) | Independent |
|---|---|---|---|---|
| 5% of days | 12 days | 6.8 | 10.5 | 2.0 |
| 1% of days | 4 days | 0.6 | 1.7 | 0.08 |

The Gaussian copula, fitted to the same rank correlation, predicts just over half the joint bad days at 5% and a
seventh of them at 1%. The t copula comes closer; it still undercounts, because three years hold a regime switch
that no single fixed copula describes.

## Simulating

To draw from a Gaussian copula, draw correlated normals with a Cholesky factor (B5.2) and push each through
$\Phi$. For a t copula, divide **each row** of the correlated normals by one shared $\sqrt{W/\nu}$, with
$W \sim \chi^2_\nu$, and push through $t_\nu$'s cdf. The shared divisor is what creates tail dependence: on a draw
where $W$ is small, every variable is large together.

```python
L = np.linalg.cholesky(R)
z = rng.standard_normal((n, d)) @ L.T                  # correlated normals
w = rng.chisquare(nu, size=(n, 1))                     # one draw per row, shared by every column
u = stats.t.cdf(z / np.sqrt(w / nu), nu)               # t copula; stats.norm.cdf(z) for the Gaussian
```

This is the standard $t_\nu$, with $\mathbf{R}$ as its shape matrix. B5.2's assessment scaled its multivariate $t$
by $\sqrt{(\nu - 2)/W}$ instead, so that the matrix was the covariance; that rescaling leaves the copula unchanged,
but then the coordinates are no longer $t_\nu$ and `stats.t.cdf(..., nu)` would not give uniforms. Dividing each column by
its own chi-square draw instead gives the right marginals and the wrong dependence: it is a classic, silent bug. Finally, give the uniforms marginals: an empirical quantile, a KDE (B5.6) or a fitted tail
(B5.8), $X_j = F_j^{-1}(U_j)$.

## The caveat

A copula fitted to three years is one dependence structure for all of them. The sleeves' real behaviour switches:
loosely tied in calm markets, bound in crises. A t copula is a better compromise than a Gaussian one because it puts
some of that crisis behaviour into every day's tail, but it cannot know when a crisis is coming, and its $\nu$ is
estimated from a handful of joint extremes. Four joint 1% days are not much to fit a tail on.
