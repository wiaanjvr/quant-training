# Singular Value Decomposition

Tobias runs a style analysis on Halberd Active Equity (HAEF). He regresses its daily returns on five products
the firm can buy instead: the Meridian World Equity Index ETF (MWEI), the Meridian World Equity Index Fund
(MWEF), government bonds (SGBE), gold (KGLD) and property (CPIT). MWEI and MWEF hold the same index portfolio
in two wrappers, as near to two share classes of one fund as makes no difference, and their returns correlate
at 0.9999. The regression says Halberd is $-0.45$ MWEI and $+1.50$ MWEF. On the first half of the history it
says $-0.16$ and $+1.19$, and on the second half $-0.73$ and $+1.79$. The sum is about 1.05 every time. The
split is noise.

Throughout, $\mathbf{X}$ is a $T \times k$ matrix of daily returns, **centred**: each column minus its mean.
Regressing centred returns without an intercept gives exactly the slopes of a regression with one.

## The decomposition

Every matrix, of any shape, factorises as

$$
\mathbf{X} = \mathbf{U}\boldsymbol{\Sigma}_s\mathbf{V}^\top = \sum_{i=1}^{k} s_i\,\mathbf{u}_i\mathbf{v}_i^\top
$$

$\mathbf{U}$ ($T \times k$) has orthonormal columns. $\mathbf{V}$ ($k \times k$) is orthogonal, and
$\boldsymbol{\Sigma}_s = \operatorname{diag}(s_1, \ldots, s_k)$ holds the **singular values**
$s_1 \ge s_2 \ge \cdots \ge 0$. Read from right to left, every matrix rotates, stretches along perpendicular
axes, and rotates again: $\mathbf{X}\mathbf{v}_i = s_i\mathbf{u}_i$. As with eigenvectors, $\mathbf{u}_i$ and $\mathbf{v}_i$
can be negated together.

```python
U, s, Vt = np.linalg.svd(X, full_matrices=False)    # s descending; the rows of Vt are the v_i
```

## The eigen connection

Multiply out $\mathbf{X}^\top\mathbf{X} = \mathbf{V}\boldsymbol{\Sigma}_s\mathbf{U}^\top\mathbf{U}\boldsymbol{\Sigma}_s\mathbf{V}^\top =
\mathbf{V}\boldsymbol{\Sigma}_s^2\mathbf{V}^\top$. That is a spectral decomposition (B1.5): the right singular vectors are the
eigenvectors of $\mathbf{X}^\top\mathbf{X}$, and its eigenvalues are the squared singular values. For centred returns,
$\hat{\boldsymbol{\Sigma}} = \mathbf{X}^\top\mathbf{X}/(T - 1)$ has eigenvalues $s_i^2/(T - 1)$. The SVD of the returns contains the
eigen-structure of their covariance matrix. Computing the SVD *through* $\mathbf{X}^\top\mathbf{X}$ squares the
condition number (B1.7), so libraries work on $\mathbf{X}$ directly.

## Rank and conditioning

The **rank** is the number of non-zero singular values. In floating point, nothing is exactly zero, so the
**numerical rank** counts those above a tolerance relative to the largest. The condition number is
$\kappa = s_1/s_k$, which is what `np.linalg.cond` computes.

For Tobias's five products the singular values are 0.50, 0.26, 0.22, 0.069 and 0.0034, so $\kappa \approx 150$.
B1.7 quoted about 8,300 for the same pair; that matrix also held a column of ones, about a hundred times larger
than daily returns, and centring removes that mismatch of scale.
The last right singular vector is $(-0.707, 0.707, 0, 0, 0)$: MWEF minus MWEI, the one combination the history
barely moves along. The least-squares solution (B1.7) shows why that matters:

$$
\hat{\boldsymbol{\beta}} = \sum_{i=1}^{k} \frac{\mathbf{u}_i^\top\mathbf{y}}{s_i}\,\mathbf{v}_i
$$

Each term divides by a singular value. The fifth divides by 0.0034, so whatever small part of Halberd's
returns happens to line up with MWEF minus MWEI is magnified about 150 times as much as the first term, and
it lands entirely on the split between MWEI and MWEF. The data fixes their sum and almost nothing about their
difference.

## Low-rank approximation

Keeping only the first $r$ terms gives

$$
\mathbf{X}_r = \sum_{i=1}^{r} s_i\,\mathbf{u}_i\mathbf{v}_i^\top, \qquad \|\mathbf{X} - \mathbf{X}_r\|_F^2 = \sum_{i > r} s_i^2
$$

where $\|\cdot\|_F^2$ is the sum of squared entries. No matrix of rank $r$ is closer to $\mathbf{X}$ (the
Eckart–Young theorem), and the share of the total kept is $\sum_{i \le r} s_i^2 / \sum_i s_i^2$. For the five
products, one term keeps 68%, three keep 98.7% and four keep 99.997%. The fifth direction is almost empty.

## The pseudo-inverse

The **pseudo-inverse** inverts what can be inverted and drops the rest:

$$
\mathbf{X}^+ = \mathbf{V}\boldsymbol{\Sigma}_s^+\mathbf{U}^\top, \qquad (\boldsymbol{\Sigma}_s^+)_{ii} = \begin{cases} 1/s_i & s_i > \text{cut-off} \\ 0 & \text{otherwise} \end{cases}
$$

$\hat{\boldsymbol{\beta}} = \mathbf{X}^+\mathbf{y}$ is the least-squares solution. When several fit equally well, because
$\mathbf{X}$ is rank-deficient or the system has more unknowns than equations, it is the one with the smallest length
$\|\boldsymbol{\beta}\|$. Truncating at a cut-off is the same as regressing on the low-rank $\mathbf{X}_r$.

```python
beta = np.linalg.pinv(X, rcond=0.05) @ y      # drop singular values below 0.05 times the largest
```

A cut-off between 0.069 and 0.0034 removes exactly the duplicate direction. Halberd becomes 0.525 MWEI and 0.525
MWEF over the whole history, 0.517 of each on the first half and 0.532 of each on the second. The fit barely
changes: $R^2$ falls from 0.9476 to 0.9473.

## What a professional adds

Truncation did not discover how Halberd divides its money between two wrappers of one index. It imposed the
smallest-length convention, an equal split, because the data cannot tell them apart. The cleaner fix is to
merge the two into one driver or to drop one. Where a cut-off is used, the choice is a judgement, and it
should be reported with the results.
