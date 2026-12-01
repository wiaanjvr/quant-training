# Eigenvalues and eigenvectors

The equity sleeve holds forty names, the forty largest companies in the universe by dollar market value,
across ten sectors and four currencies. On a bad day nearly all of them fall at once. Ingrid's question is
which single combination of the forty carries the most risk. The answer is a direction in which the
covariance matrix stretches more than in any other, and finding such directions is what eigenvectors do.

Returns here are daily, in each share's own currency. A dollar-based client would carry currency risk as
well; this lesson leaves it out on purpose.

As in B1.1, vectors are 1-D NumPy arrays of shape `(n,)`; an eigenvector is one of them, and a matrix of
eigenvectors holds them as its **columns**.

## Directions a matrix only stretches

Most vectors change direction when a matrix acts on them. An **eigenvector** $\mathbf{v} \neq \mathbf{0}$ does not:

$$
\mathbf{A}\mathbf{v} = \lambda\mathbf{v}
$$

The matrix only scales it, by the **eigenvalue** $\lambda$. In the widget, eigenvectors are the dashed lines
that the plane is stretched along without being turned. $\mathbf{v}$ and $-\mathbf{v}$ (or any multiple) are the same
eigen-direction, so a computed eigenvector has an arbitrary sign; normalise it to unit length,
$\|\mathbf{v}\|_2 = 1$, and pick the sign by a convention.

For a 2 by 2 matrix the eigenvalues solve the **characteristic equation**

$$
\lambda^2 - \operatorname{tr}(\mathbf{A})\,\lambda + \det(\mathbf{A}) = 0
$$

so their sum is the trace (the diagonal's sum) and their product the determinant (B1.3). For each $\lambda$, an
eigenvector of $\begin{bmatrix} a & b \\ b & d \end{bmatrix}$ with $b \ne 0$ is $(b, \lambda - a)$, scaled to unit
length. When $b = 0$ the matrix is diagonal and the axes are the eigenvectors; when it is also a multiple of
the identity, every direction is one.

## Symmetric matrices, and the spectral decomposition

A covariance matrix is symmetric, and symmetric matrices behave well: their eigenvalues are real, and their
eigenvectors can be chosen at right angles to one another. Stack the unit eigenvectors as the columns of
$\mathbf{V}$ and the eigenvalues on the diagonal of $\boldsymbol{\Lambda}$:

$$
\boldsymbol{\Sigma} = \mathbf{V}\boldsymbol{\Lambda}\mathbf{V}^\top = \sum_{k=1}^{n} \lambda_k \mathbf{v}_k \mathbf{v}_k^\top, \qquad \mathbf{V}^\top\mathbf{V} = \mathbf{I}
$$

For a covariance matrix each $\lambda_k$ is the variance of the combination $\mathbf{v}_k^\top\mathbf{r}$, so none is
negative, they add up to the total variance $\operatorname{tr}(\boldsymbol{\Sigma})$, and the combinations are
uncorrelated with each other. Any weight vector is a linear combination of the eigenvectors (B1.1),
$\mathbf{w} = \sum_k (\mathbf{v}_k^\top\mathbf{w})\,\mathbf{v}_k$, and the quadratic form of B1.4 splits accordingly:

$$
\mathbf{w}^\top\boldsymbol{\Sigma}\mathbf{w} = \sum_{k=1}^{n} \lambda_k (\mathbf{v}_k^\top\mathbf{w})^2
$$

A portfolio's variance is its exposure to each independent direction, squared, times that direction's
variance.

```python
values, vectors = np.linalg.eigh(Sigma)     # symmetric: ascending eigenvalues, eigenvectors as columns
values, vectors = values[::-1], vectors[:, ::-1]   # largest first
```

Use `eigh` for symmetric matrices. `np.linalg.eig` is for general ones: it returns eigenvalues in no
particular order, and possibly as complex numbers.

## The riskiest combination

Variance grows with the size of the weights, so "most risky" needs a yardstick. Measured per unit of
Euclidean length, the largest value of $\mathbf{w}^\top\boldsymbol{\Sigma}\mathbf{w}$ over all $\|\mathbf{w}\|_2 = 1$ is
$\lambda_1$, reached at $\mathbf{w} = \mathbf{v}_1$. The ratio $\mathbf{v}^\top\boldsymbol{\Sigma}\mathbf{v} / \mathbf{v}^\top\mathbf{v}$ is the
**Rayleigh quotient**, and it is how an eigenvalue is read off an eigenvector. The smallest eigenvalue is
the least variance any unit-length combination can have.

For the forty names, $\mathbf{v}_1$ has every entry positive: it is the market, everything rising and falling
together, and $\lambda_1$ is about 30% of the total variance. A unit-length vector is not a portfolio, though.
Its entries add up to about 6, not 1; dividing by that sum turns it into weights you can hold, and only
makes sense when the sum is not close to zero.

## Power iteration

Multiply any starting vector by $\boldsymbol{\Sigma}$ again and again, rescaling to unit length each time:

$$
\mathbf{v} \leftarrow \frac{\boldsymbol{\Sigma}\mathbf{v}}{\|\boldsymbol{\Sigma}\mathbf{v}\|}
$$

Each step stretches the part of $\mathbf{v}$ along $\mathbf{v}_k$ by $\lambda_k$, so the top direction wins and the
rest fade by a factor of about $\lambda_2/\lambda_1$ per step: quickly when the top eigenvalue stands out,
slowly when the top two are close. Start from a random vector drawn from a seeded generator, as A3.2 taught,
so that the start almost surely has some part along $\mathbf{v}_1$ and the run can be reproduced. On a
covariance matrix, whose eigenvalues are not negative, it finds the largest; on a general matrix it finds the
eigenvalue largest in absolute value.

## What a professional adds

Eigenvectors of a sample covariance matrix are estimates. The top one is usually stable; the bottom ones
describe the combinations that happened to vary least in this sample, often long-short bets between near
neighbours, and they are the least reliable of all. B1.9 builds principal component analysis on these
ideas and shows how they move through time.
