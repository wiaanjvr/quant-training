# Positive-definite matrices

Ingrid's stress test applies her own stress volatilities to a correlation matrix measured in her history
sheet. The Whitlock Family Trust follows the flagship balanced portfolio with three differences: it holds the
Meridian World Equity Index Fund (MWEF) instead of the Meridian ETF (MWEI), and five points more in government
bonds and five fewer in gold. Its tracking error against the flagship, the volatility of the difference
between the two portfolios, came out as the square root of a negative number. A variance cannot be negative.
The matrix is the problem.

As before, vectors are 1-D arrays of shape `(n,)`, $\boldsymbol{\Sigma}$ is a covariance matrix and $\mathbf{C}$ a
correlation matrix, with $\boldsymbol{\Sigma} = \mathbf{D}\mathbf{C}\mathbf{D}$ (B1.4).

## Which matrices can be covariance matrices

A symmetric matrix $\mathbf{A}$ is **positive semi-definite** (PSD) when $\mathbf{w}^\top\mathbf{A}\mathbf{w} \ge 0$ for every
vector $\mathbf{w}$, and **positive definite** (PD) when $\mathbf{w}^\top\mathbf{A}\mathbf{w} > 0$ for every $\mathbf{w} \ne \mathbf{0}$.

Every covariance matrix estimated from one complete history is PSD, because
$\mathbf{w}^\top\hat{\boldsymbol{\Sigma}}\mathbf{w}$ is the sample variance of the combined returns $\mathbf{X}\mathbf{w}$, and a sum of
squares cannot be negative. It is PD unless some combination had zero variance: an exact duplicate, or
fewer days than assets.

The spectral decomposition of B1.5 turns the definition into a test:

$$
\mathbf{w}^\top\mathbf{A}\mathbf{w} = \sum_{k=1}^{n} \lambda_k (\mathbf{v}_k^\top\mathbf{w})^2
$$

| Eigenvalues | The matrix is | Every $\mathbf{w}^\top\mathbf{A}\mathbf{w}$ is |
|---|---|---|
| all $\lambda_k > 0$ | positive definite | positive, for $\mathbf{w} \ne \mathbf{0}$ |
| all $\lambda_k \ge 0$, some zero | positive semi-definite, singular | never negative; zero along the null directions |
| some $\lambda_k < 0$ | indefinite | negative along $\mathbf{v}_k$ |

A positive determinant is not enough: two negative eigenvalues multiply to a positive number.

## How sensible correlations go wrong

A unit diagonal, symmetry and entries between $-1$ and $1$ are necessary, but they are not sufficient. Three
assets with $\rho_{12} = \rho_{13} = 0.9$ and $\rho_{23} = -0.5$ pass every one of those tests, yet the first is
almost the second and almost the third, which are supposed to move against each other. The smallest
eigenvalue is $-0.55$. For $n$ assets with one common correlation $\rho$ the eigenvalues are
$1 + (n-1)\rho$ and $1 - \rho$, so $\rho$ cannot go below $-1/(n-1)$.

Ingrid's matrix broke in a subtler way. Her sheet has MWEF only from 17 June 2026, when it joined the approved
list. pandas' `history.corr()` skips missing values **pair by pair**: MWEF's correlations come from fewer
than a hundred days, and every other pair from three years. These are no longer the correlations of one
dataset, so nothing makes them consistent. MWEI and MWEF track the same index, so their correlation is
0.9997. Yet MWEF's correlation with bonds is $-0.56$ and MWEI's is $-0.45$. That cannot be true of two series
that move together to four decimal places, and the smallest eigenvalue is $-0.017$. The trust's active
weights are $-0.40$ in MWEI, $+0.40$ in MWEF, $+0.05$ in bonds and $-0.05$ in gold. Scaled by the stress
volatilities, they point almost exactly along that eigenvector.

`history.dropna().corr()` measures every pair on the same 96 days, so it is PSD again.

## Cholesky factorisation

A PD matrix factorises as $\mathbf{A} = \mathbf{L}\mathbf{L}^\top$, with $\mathbf{L}$ lower-triangular and its diagonal
positive. Column by column, for $i > j$:

$$
L_{jj} = \sqrt{A_{jj} - \sum_{k<j} L_{jk}^2}, \qquad L_{ij} = \frac{1}{L_{jj}}\Big(A_{ij} - \sum_{k<j} L_{ik}L_{jk}\Big)
$$

For $\begin{bmatrix} 4 & 2 \\ 2 & 5 \end{bmatrix}$ this gives $L_{00} = 2$, $L_{10} = 1$ and
$L_{11} = \sqrt{5 - 1} = 2$.

The factor exists, and is unique, exactly when $\mathbf{A}$ is PD. If $\mathbf{A}$ is not, some quantity under the
square root comes out zero or negative. That makes Cholesky the cheapest test of positive definiteness: about
half the work of the LU factorisation inside `solve`.

```python
L = np.linalg.cholesky(Sigma)    # lower-triangular; raises LinAlgError if Sigma is not PD
```

`scipy.linalg.cholesky` returns the **upper** factor $\mathbf{L}^\top$ unless you pass `lower=True`. In floating
point, a matrix that is singular in exact arithmetic may pass or fail by a rounding error, so judge
semi-definiteness by the eigenvalues, with a tolerance.

## Simulating correlated returns

If the rows of $\mathbf{Z}$ are independent standard normal draws, so that their covariance is $\mathbf{I}$, then each
row of $\mathbf{X} = \mathbf{Z}\mathbf{L}^\top$ has covariance $\mathbf{L}\mathbf{I}\mathbf{L}^\top = \boldsymbol{\Sigma}$:

```python
rng = np.random.default_rng(20261201)
Z = rng.standard_normal((T, n))   # T days of independent shocks, drawn only from rng (A3.2)
X = Z @ L.T                       # T days of returns with covariance Sigma
```

This is how Ingrid's scenarios become simulated days, and it is why an indefinite matrix stops a stress test
outright: it has no Cholesky factor, and no set of returns could have it as their covariance.

## Repairing a broken matrix

Write $\mathbf{C} = \mathbf{V}\boldsymbol{\Lambda}\mathbf{V}^\top$:

1. raise every eigenvalue below a small floor $\varepsilon > 0$ to $\varepsilon$;
2. rebuild $\mathbf{B} = \mathbf{V}\max(\boldsymbol{\Lambda}, \varepsilon)\mathbf{V}^\top$;
3. restore the unit diagonal by dividing entry $(i, j)$ by $\sqrt{B_{ii}B_{jj}}$.

Step 3 is $\mathbf{D}_B^{-1/2}\mathbf{B}\mathbf{D}_B^{-1/2}$, which keeps a PD matrix PD, so Cholesky succeeds afterwards.
With a floor of zero the result would be singular. Clipping gives the nearest matrix with eigenvalues of at
least $\varepsilon$, measured by the sum of squared differences of the entries, but only before step 3.
Higham's alternating projections find the true nearest correlation matrix; for a small break like Ingrid's
the difference is small.

## What a professional adds

A repair is mechanical, and it is not a measurement. Clipping spreads the correction across the matrix, and
here it lowers the MWEI and MWEF correlation from 0.9997 to 0.983, the one entry nobody doubted. Fix the
data first: measure on a common window, or fetch the history that is missing (MWEF has published a NAV
since 2009). Repair only what cannot be fixed, and say what the repair changed.
