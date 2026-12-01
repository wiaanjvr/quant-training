# Principal Component Analysis

Eleanor's model portfolios hold the forty names of the equity sleeve: ten sectors, four currencies, no name
above a few per cent. She believes that makes them diversified. Her question is how many genuinely independent
bets the forty names contain. Principal component analysis answers it by finding the directions in which
the forty returns actually vary, largest first.

Returns are simple daily returns in each share's own currency, as in B1.5. $\mathbf{X}$ is the $T \times n$
returns matrix (782 days, 40 names), and `centred` is $\mathbf{X}$ with each column's mean removed.

## Principal components

The first principal component is the unit-length combination of the forty with the largest variance. The
second is the one with the largest variance among those uncorrelated with the first, and so on down. B1.5
showed that these are the eigenvectors of the covariance matrix, and that their variances are its eigenvalues.
B1.8 showed that the SVD of the centred returns delivers both at once:

$$
\mathbf{X}_c = \mathbf{U}\boldsymbol{\Sigma}_s\mathbf{V}^\top, \qquad \hat{\boldsymbol{\Sigma}} = \frac{\mathbf{X}_c^\top\mathbf{X}_c}{T - 1} = \mathbf{V}\,\frac{\boldsymbol{\Sigma}_s^2}{T - 1}\,\mathbf{V}^\top
$$

```python
centred = X - X.mean(axis=0)
U, s, Vt = np.linalg.svd(centred, full_matrices=False)
components = Vt.T                        # (n, n): one column per component, the loadings on each name
variances = s**2 / (len(X) - 1)          # the eigenvalues of the covariance matrix, largest first
scores = centred @ components            # (T, n): each day's return along each component, equal to U * s
```

The SVD route never forms the covariance matrix, so it loses fewer digits. The **scores** are the daily
returns of each component, and they are uncorrelated with one another. A component's sign is arbitrary. The
firm signs each one so that its loadings add up to a positive number, as in B1.5, and orders them largest
first. With that convention the same data gives the same output on any machine, which is part of what A3.13
meant by reproducible. The convention only bites when the sum is clearly non-zero, so a check compares
components up to sign.

## Explained variance

The **explained variance ratio** of component $k$ is $\lambda_k / \sum_j \lambda_j$, and the cumulative ratio says
how much of the total variance the first $k$ components hold together. For the forty names:

| Component | Share of variance | Cumulative |
|---|---|---|
| 1 | 29.9% | 29.9% |
| 2 | 5.9% | 35.8% |
| 3 | 5.1% | 40.9% |
| 4 | 4.5% | 45.4% |
| 5 | 3.7% | 49.1% |

Eighteen components are needed for 80% and twenty-five for 90%. A **scree plot**, the ratios as bars, shows a
cliff after the first and a long gentle slope after it. Thresholds such as 80% are conventions. A rough
yardstick for what counts as more than noise is that forty unrelated series observed for 782 days would
produce correlation-matrix eigenvalues up to about $(1 + \sqrt{40/782})^2 \approx 1.5$ by chance alone. The
sleeve's correlation matrix has eigenvalues of 12.5 and 1.9, and then 1.5, 1.4, 1.3 and so on, hugging that edge.

## Interpreting the components

The first component has a positive loading on every one of the forty names. Its scores correlate at 0.995
with the equally weighted sleeve and at 0.90 with the firm's universe index. The index is lower because it
holds sixty names and is measured in dollars, while the sleeve's returns are in local currencies. The first
component is the market. The next few are mostly sectors, or single companies: the second is led by
Halcyon Data and the technology names, the third by Basalt Aggregates and the other materials names, the
fourth by Elmstead Biosciences, and the fifth by the two energy names, Meridian Oil and Solent Power.

So how many bets are there? Among the forty names, one large one and many small ones. In a long-only
portfolio, though, the small ones mostly cancel, and B1.5 found that 99% of the equally weighted sleeve's
variance lies on the first component. The answer depends on the portfolio, which is the question B1.B1 asks of
each model.

## What PCA cannot tell you

Components are **statistical, not economic**. PCA finds directions of variance in one sample. It does not know
what a sector is, and the names attached to components are interpretations. Close eigenvalues make the
interpretation fragile. Components 2 to 5 carry 5.9%, 5.1%, 4.5% and 3.7%, so a slightly different sample can
rotate them into one another.

They are also **unstable through time**. Measured within each regime of `regimes.csv`, the first component's
share of the variance is about 20% in bull and calm spells, 32% in the bear market and 54% in the
high-volatility spells. Its direction barely moves: it lines up with the full-sample market component at 0.98 or
better in every regime. Components 2 to 5, compared one by one, can line up at below 0.1. Compared as a
four-dimensional space, through the singular values of $\mathbf{V}_a^\top\mathbf{V}_b$ (the cosines of the angles
between the two spaces), they overlap far better. Part of that instability is estimation noise: the
high-volatility spells have 57 days for 40 names.

## What a professional adds

PCA on covariances lets the most volatile names dominate. PCA on correlations, standardised returns, gives
each name equal say, and the two can rank components differently. State which one you used, and do not present
a component as a cause.
