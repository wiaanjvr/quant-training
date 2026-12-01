# Matrix decompositions

Naledi's planning model holds 300 target portfolios. Each one is a mix of six exposures: UK equities,
overseas equities, government bonds, corporate bonds, property and cash. Each must be met with the same six
approved funds. Dev's script inverts the same 6 by 6 matrix 300 times, once per portfolio. On Naledi's laptop
and on the office server it gives answers that differ in the fifteenth decimal place, and Dev would like to
know which machine is wrong.

As in B1.3, the system is $\mathbf{A}\mathbf{w} = \mathbf{b}$: $\mathbf{A}$ has one row per exposure and one column per
fund, $\mathbf{w}$ holds the fund weights and $\mathbf{b}$ a portfolio's target.

## Factorise once, solve many times

Gaussian elimination (B1.3) records its work as a **factorisation**. With the row swaps of partial pivoting in
a permutation matrix $\mathbf{P}$, it writes

$$
\mathbf{P}\mathbf{A} = \mathbf{L}\mathbf{U}
$$

with $\mathbf{L}$ lower-triangular (ones on its diagonal) and $\mathbf{U}$ upper-triangular. Factorising costs
about $\tfrac{2}{3}n^3$ operations, once. Each right-hand side then needs only a forward substitution with
$\mathbf{L}$ and a back substitution with $\mathbf{U}$: about $2n^2$. Inverting costs about $2n^3$, three times the
factorisation, and multiplying by the inverse is less accurate as well (B1.3).

```python
import scipy.linalg

factors = scipy.linalg.lu_factor(A)              # once
W = scipy.linalg.lu_solve(factors, B)            # B is (n, m): one column per portfolio
W = np.linalg.solve(A, B)                        # the same, factorising once inside
```

Put the 300 targets in the columns of $\mathbf{B}$ and one call solves $\mathbf{A}\mathbf{W} = \mathbf{B}$ for every
portfolio. In Python the larger saving is often the overhead: one call instead of 300.

## Why two machines disagree

Floating-point addition is not associative: $(a + b) + c$ and $a + (b + c)$ can differ in the last bit.
Different libraries, processors and numbers of threads add in different orders. Two correct programs
therefore agree only to within rounding, and the condition number bounds how far apart they can drift:
roughly $\kappa(\mathbf{A})$ times machine precision, about $2.2 \times 10^{-16}$. Naledi's matrix has
$\kappa \approx 25$, so differences near $10^{-15}$ are expected and harmless. Compare results within a tolerance,
never with `==`. A disagreement in the third decimal place would be a different matter: a sign of an
ill-conditioned system, not of a faulty machine.

To show that the change is worth making, benchmark it as A3.12 taught. Time the same work on the same inputs,
check first that the two answers agree, warm up, and report the median of several runs.

## Orthogonality and projection

Vectors are **orthogonal** when their dot product is zero. A matrix $\mathbf{Q}$ has **orthonormal columns** when
each column has length one and is orthogonal to the others: $\mathbf{Q}^\top\mathbf{Q} = \mathbf{I}$. The
**projection** of a vector $\mathbf{y}$ onto the span of those columns is the nearest point in it:

$$
\hat{\mathbf{y}} = \mathbf{Q}\mathbf{Q}^\top\mathbf{y}, \qquad \mathbf{r} = \mathbf{y} - \hat{\mathbf{y}}, \qquad \mathbf{Q}^\top\mathbf{r} = \mathbf{0}
$$

The residual is orthogonal to every column, so lengths add as in Pythagoras:
$\|\mathbf{y}\|^2 = \|\hat{\mathbf{y}}\|^2 + \|\mathbf{r}\|^2$.

## Least squares

Tobias's questions are tall systems, more equations than unknowns. Take 782 days of a fund's returns
$\mathbf{y}$ and a $T \times k$ matrix $\mathbf{X}$ holding a column of ones and the returns of the drivers he
explains them with. No exact $\boldsymbol{\beta}$ exists. **Least squares** chooses the one that makes the residuals
as small as possible:

$$
\hat{\boldsymbol{\beta}} = \arg\min_{\boldsymbol{\beta}} \|\mathbf{y} - \mathbf{X}\boldsymbol{\beta}\|^2
\quad\Longleftrightarrow\quad \mathbf{X}^\top(\mathbf{y} - \mathbf{X}\hat{\boldsymbol{\beta}}) = \mathbf{0}
$$

The fitted values $\mathbf{X}\hat{\boldsymbol{\beta}}$ are the projection of $\mathbf{y}$ onto the span of the columns, and the
residual is orthogonal to every column. The column of ones gives an intercept, so the residuals add up to
zero. The share of variance explained is $R^2 = 1 - \|\mathbf{r}\|^2 / \|\mathbf{y} - \bar{y}\|^2$.

## QR factorisation

Any $\mathbf{X}$ with independent columns factorises as $\mathbf{X} = \mathbf{Q}\mathbf{R}$, where $\mathbf{Q}$ ($T \times k$) has
orthonormal columns and $\mathbf{R}$ ($k \times k$) is upper-triangular. **Gram–Schmidt** builds $\mathbf{Q}$ a
column at a time. It takes each column of $\mathbf{X}$, subtracts its projection onto the columns of $\mathbf{Q}$
found so far, and scales what is left to length one. The lengths and dot products it uses are the entries of
$\mathbf{R}$, with $R_{ij} = \mathbf{q}_i^\top\mathbf{x}_j$. Then

$$
\|\mathbf{y} - \mathbf{X}\boldsymbol{\beta}\| \text{ is smallest when } \mathbf{R}\hat{\boldsymbol{\beta}} = \mathbf{Q}^\top\mathbf{y}
$$

and this is solved by back substitution, from the last unknown up. `np.linalg.qr` uses Householder reflections,
which keep $\mathbf{Q}$ orthonormal even when columns are nearly dependent. Gram–Schmidt slowly loses that
orthogonality, and the modified version, which projects out one column at a time from the running
remainder, loses it less.

## The normal equations, and why the firm avoids them

Multiplying out the orthogonality condition gives the **normal equations** $\mathbf{X}^\top\mathbf{X}\hat{\boldsymbol{\beta}} =
\mathbf{X}^\top\mathbf{y}$. When the columns are independent, $\mathbf{X}^\top\mathbf{X}$ is positive definite, so the Cholesky
factorisation of B1.6 solves them quickly. The catch is that
$\kappa(\mathbf{X}^\top\mathbf{X}) = \kappa(\mathbf{X})^2$. With the Meridian ETF and the Meridian fund both among the drivers,
$\kappa(\mathbf{X}) \approx 8{,}300$ and $\kappa(\mathbf{X}^\top\mathbf{X}) \approx 68$ million. Squaring the condition
number doubles the number of digits lost. QR works on $\mathbf{X}$ itself, so it loses only half as many.

## What a professional adds

A factorisation is worth keeping only while its matrix is unchanged: a new fund on the approved list means a
new factorisation. And least squares answers precisely the question it was given. A fit to three years of
history describes how returns moved together on the same days, which is not a forecast of how they will
move next year.
