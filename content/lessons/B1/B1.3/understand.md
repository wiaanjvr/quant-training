# Linear systems, inverses and determinants

Naledi's client wants 60% equities, 30% bonds and 10% cash, built from three funds on the approved list.
Each fund's factsheet gives its own split. The question "how much of each fund?" is three equations in three
unknowns, and how reliably it can be answered depends on the funds, not on the software.

As in B1.1, vectors are 1-D NumPy arrays of shape `(n,)`: `b` and the solution `w` below are both 1-D, and
`A @ w` is the matrix-vector product.

## The system

Put each fund's split in a **column** of $\mathbf{A}$ (rows are equities, bonds and cash), the unknown fund weights
in $\mathbf{w}$, and the target in $\mathbf{b}$:

$$
\underbrace{\begin{bmatrix} 0.25 & 0.55 & 0.97 \\ 0.55 & 0.40 & 0.00 \\ 0.20 & 0.05 & 0.03 \end{bmatrix}}_{\mathbf{A}:\ \text{asset classes} \times \text{funds}}
\begin{bmatrix} w_1 \\ w_2 \\ w_3 \end{bmatrix}
= \begin{bmatrix} 0.60 \\ 0.30 \\ 0.10 \end{bmatrix}
$$

Row one says the funds' equity shares, weighted by how much of each the client holds, add up to 60%.
$\mathbf{A}\mathbf{w}$ is a combination of the funds' columns (B1.1), so the question is whether $\mathbf{b}$ lies in their
span and, if so, with which coefficients. Because every column and the target add up to one, any solution adds
up to one as well: $\mathbf{1}^\top\mathbf{w} = \mathbf{1}^\top\mathbf{A}\mathbf{w} = \mathbf{1}^\top\mathbf{b} = 1$.

## Solving by elimination

Subtract multiples of one equation from the others until each unknown appears in one equation fewer, then
solve from the bottom up. That is **Gaussian elimination**, and it is what `np.linalg.solve` does in compiled
code (as an LU factorisation, which B1.7 takes apart).

```python
w = np.linalg.solve(A, b)        # never np.linalg.inv(A) @ b
np.allclose(A @ w, b)             # True: the residual A w - b is rounding error
```

By hand, one refinement matters: before eliminating with row $k$, swap in the remaining row with the largest
entry in column $k$ (**partial pivoting**). Dividing by a tiny pivot magnifies rounding error, and a zero
pivot stops the method even when the system has a perfectly good answer.

## The inverse

The **inverse** $\mathbf{A}^{-1}$ undoes $\mathbf{A}$: $\mathbf{A}^{-1}\mathbf{A} = \mathbf{I}$, so $\mathbf{w} = \mathbf{A}^{-1}\mathbf{b}$ on
paper. For a 2 by 2 matrix,

$$
\begin{bmatrix} a & b \\ c & d \end{bmatrix}^{-1} = \frac{1}{ad - bc}\begin{bmatrix} d & -b \\ -c & a \end{bmatrix}
$$

It exists exactly when no column is a combination of the others. When one is, two different weight vectors
give the same mix, and nothing can tell them apart. Two share classes of the same fund are the plainest case:
identical columns.

## The determinant

The **determinant** measures how a matrix scales volume: the unit square becomes a parallelogram of area
$|\det \mathbf{A}|$ (the widget in B1.2 shows it as "Area scales by"), and a negative sign means the plane is
flipped. For 2 by 2 it is $ad - bc$; for 3 by 3, expand along the first row:

$$
\det \mathbf{A} = a_{11}\det\mathbf{M}_{11} - a_{12}\det\mathbf{M}_{12} + a_{13}\det\mathbf{M}_{13}
$$

where $\mathbf{M}_{1j}$ is $\mathbf{A}$ with row 1 and column $j$ deleted. $\det \mathbf{A} = 0$ means the matrix squashes
space onto something flatter, and then it has no inverse. Two assets that are perfect copies, each with
variance $\sigma^2$, have the covariance matrix $\begin{bmatrix} \sigma^2 & \sigma^2 \\ \sigma^2 & \sigma^2 \end{bmatrix}$,
with determinant $\sigma^4 - \sigma^4 = 0$: singular for the same reason.

On a computer, "zero" rarely arrives exactly. The determinant of Naledi's matrix with both Otterburn share
classes comes out near $-10^{-19}$, and the size of a determinant also depends on units: write the factsheets
in per cent and every 3 by 3 determinant grows a million-fold while the problem is unchanged. **A determinant
says whether a matrix is singular in exact arithmetic; it does not say how close to singular it is.**

## Conditioning

The **condition number** $\kappa(\mathbf{A})$ does say that. It is the ratio of the most a matrix stretches any
direction to the least (`np.linalg.cond(A)`), it is at least 1, and it does not change when the whole
matrix is rescaled. It bounds how input errors grow:

$$
\frac{\|\delta\mathbf{w}\|}{\|\mathbf{w}\|} \lesssim \kappa(\mathbf{A}) \times \text{(relative error in } \mathbf{A} \text{ or } \mathbf{b})
$$

Factsheets are rounded to a tenth of a percentage point. With $\kappa \approx 15$ that rounding barely
matters. Kingsmere, Otterburn and Rydal give $\kappa \approx 250$, because Otterburn and Rydal are nearly the
same fund: the only way to tell them apart is a huge long-short bet, and nudging Rydal's equity share by
0.001 moves two of the weights by half the client's money. Three *different* funds can do the same: Tolland
Growth is almost exactly a blend of a bond fund and an equity fund, so those three together are nearly
dependent. A condition number around $10^{16}$, the reciprocal of float precision, means singular in all but
name, whatever the determinant prints.

## Why not invert

`np.linalg.inv(A) @ b` computes the inverse column by column and then multiplies: about three times the work
of `solve` for one system. It is also less accurate. `solve`'s answer always fits the equations to rounding
error, while the inverse route can miss $\mathbf{b}$ by far more on a badly conditioned matrix. Neither rescues an
ill-conditioned problem. That needs different funds, not more decimal places.

## What a professional adds

A solver that returns numbers for every input is dangerous. Report the condition number with the weights,
refuse a singular system with a clear message, and remember that a negative weight means selling a fund
short, which no private client can do.
