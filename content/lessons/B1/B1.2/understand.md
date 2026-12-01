# Matrix operations and multiplication

The Marchetti family's statement lists four funds. Eleanor's question is about companies: how much of the
family's money sits in Pennant Financial? The answer passes through two tables. One says how much each family
holds in each fund; the other says how much of each fund is in each company. Multiplying one by the other
removes the funds from the middle, and that operation, matrix multiplication, is this lesson.

As in B1.1, a vector is a 1-D NumPy array of shape `(n,)`, and `w @ r` between two of them is $\mathbf{w}^\top\mathbf{r}$.
Matrices are 2-D arrays, and their shapes are written `(rows, columns)`.

## Adding and scaling

Matrices of the **same shape** add entry by entry, and a scalar multiplies every entry:
$(\mathbf{A} + \mathbf{B})_{ij} = A_{ij} + B_{ij}$, $(c\mathbf{A})_{ij} = c\,A_{ij}$. In NumPy these are `A + B` and
`c * A`. Element-wise `A * B` also exists, but it is **not** matrix multiplication.

## Matrix multiplication

The product of an $m \times p$ matrix $\mathbf{A}$ and a $p \times n$ matrix $\mathbf{B}$ is the $m \times n$ matrix

$$
(\mathbf{A}\mathbf{B})_{ik} = \sum_{j=1}^{p} A_{ij} B_{jk}
$$

Entry $(i, k)$ is **row $i$ of $\mathbf{A}$ dotted with column $k$ of $\mathbf{B}$**, so a product is a table of
dot products. By hand it is three loops: over rows of $\mathbf{A}$, over columns of $\mathbf{B}$, and over the shared
index $j$ that is summed away.

```python
C = np.zeros((A.shape[0], B.shape[1]))
for i in range(A.shape[0]):
    for k in range(B.shape[1]):
        for j in range(A.shape[1]):
            C[i, k] += A[i, j] * B[j, k]
# C equals A @ B
```

The matrix-vector product of B1.1 is the special case where $\mathbf{B}$ has one column.

### Shapes first

Write the shapes down before you write the product. The inner sizes must match, and the result takes the
outer ones:

$$
(m \times p)\,(p \times n) \;\to\; (m \times n)
$$

| Product | Shapes | Result | Meaning |
|---|---|---|---|
| $\mathbf{F}\mathbf{H}$ | families by funds, funds by companies | families by companies | look-through exposure |
| $\mathbf{X}\mathbf{W}^\top$ | $T \times n$, $n \times m$ | $T \times m$ | every account's return on every day |
| $\mathbf{W}\mathbf{S}$ | $m \times n$, $n \times k$ | $m \times k$ | every account's weight in every sector |
| $\mathbf{X}^\top\mathbf{X}$ | $n \times T$, $T \times n$ | $n \times n$ | sums of products of pairs of assets |

The inner index is the thing that disappears: funds in a look-through, tickers in $\mathbf{X}\mathbf{W}^\top$, days in
$\mathbf{X}^\top\mathbf{X}$. When a product will not run, the fix is to reason about which index should vanish, not
to transpose things until NumPy stops complaining. The worse failure is silent: when two sizes happen to be
equal, a product taken the wrong way round runs and returns nonsense of the right shape.

## Composition: one map after another

A matrix is a map (B1.1), and a product is two maps applied in turn:

$$
(\mathbf{A}\mathbf{B})\mathbf{v} = \mathbf{A}(\mathbf{B}\mathbf{v})
$$

$\mathbf{B}$ acts first, then $\mathbf{A}$: the matrix nearest the vector acts first. For the look-through, take a
vector $\mathbf{r}$ of company returns. $\mathbf{H}\mathbf{r}$ is every fund's return, since a fund is a portfolio of
companies, and $\mathbf{F}(\mathbf{H}\mathbf{r})$ is every family's gain in dollars from its funds. So
$\mathbf{E} = \mathbf{F}\mathbf{H}$ maps company returns straight to family gains, and its entry
$E_{ik} = \sum_f F_{if} H_{fk}$ is family $i$'s money in company $k$, added over every fund that holds it.

Because order is the order of the steps, **matrix multiplication does not commute**: shearing then scaling
is not scaling then shearing, and $\mathbf{A}\mathbf{B} \ne \mathbf{B}\mathbf{A}$ in general. It is **associative**,
$(\mathbf{A}\mathbf{B})\mathbf{C} = \mathbf{A}(\mathbf{B}\mathbf{C})$, so a chain can be evaluated in whichever grouping is
cheaper, and the identity matrix $\mathbf{I}$, ones on the diagonal, leaves everything unchanged.

## Transpose and symmetric matrices

The **transpose** swaps rows and columns: $(\mathbf{A}^\top)_{ij} = A_{ji}$, so an $m \times n$ matrix becomes
$n \times m$. In NumPy it is `A.T`, which for a 2-D array really does swap the axes (unlike the 1-D vectors of
B1.1). Two rules carry most of the weight:

$$
(\mathbf{A}^\top)^\top = \mathbf{A}, \qquad (\mathbf{A}\mathbf{B})^\top = \mathbf{B}^\top\mathbf{A}^\top
$$

The order reverses because the shapes force it: $\mathbf{B}^\top\mathbf{A}^\top$ is $(n \times p)(p \times m)$.

A square matrix is **symmetric** when $\mathbf{A}^\top = \mathbf{A}$. Any matrix multiplied by its own transpose is
symmetric: entry $(i, k)$ of $\mathbf{W}\mathbf{W}^\top$ is account $i$'s weights dotted with account $k$'s, which
is the same number as account $k$'s dotted with account $i$'s. The covariance matrix of B1.4 is built this
way, and its symmetry is what B1.5 exploits. Computed values can differ from exact symmetry in the last
binary digits, so test it with a tolerance, as A1.1 taught for any float comparison.

## What a professional adds

A product inherits the meaning of its factors. $\mathbf{X}\mathbf{W}^\top$ with today's weights is what today's
portfolios would have returned, rebalanced back to today's weights every day; it is not any account's track
record. A look-through uses each fund's last published holdings, which may be a month old, and a fund's
weights need not add up to one: cash makes them add to less, and borrowing to more.
