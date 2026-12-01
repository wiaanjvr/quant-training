# Scalars, vectors and matrices: a portfolio is a vector

Naledi's spreadsheet has a tab per account, and every tab does the same thing: multiply each holding's weight
by that holding's return and add up. Seventy-two accounts, sixty tickers, one formula copied seventy-two
times. Linear algebra is the language in which that formula is written once. This module uses it for
everything that follows: portfolio risk, the covariance matrix, and the hidden drivers of returns.

## Scalars and vectors

A **scalar** is a single number: a return $r$, a price, a volatility $\sigma$. A **vector** is an ordered list of
numbers that belong together, written in bold: the weights of a portfolio across $n$ assets,

$$
\mathbf{w} = \begin{bmatrix} w_1 \\ w_2 \\ \vdots \\ w_n \end{bmatrix}, \qquad \mathbf{1}^\top\mathbf{w} = \sum_{j=1}^{n} w_j = 1
$$

where $\mathbf{1}$ is the vector of ones. The order matters: entry $j$ of every vector in a calculation must
refer to the same ticker. On paper a vector is a column and $\mathbf{w}^\top$ ("w transpose") is the same
numbers as a row.

**Convention for this module.** In code a vector is a **1-D NumPy array of shape `(n,)`**. NumPy does not
record whether it is a row or a column, so `w.T` is the same array, and `w @ r` between two 1-D arrays is
always the dot product. Use a 2-D shape such as `(n, 1)` only when a lesson says so. We write $n$ for the
number of assets, $T$ for the number of days and $m$ for the number of portfolios.

## The dot product

The **dot product** of two vectors of the same length multiplies matching entries and adds them up:

$$
\mathbf{w}^\top\mathbf{r} = \sum_{j=1}^{n} w_j r_j
$$

With weights $\mathbf{w}$ and one day's returns $\mathbf{r}$, it is the portfolio's return $r_p$. With a vector
of share quantities $\mathbf{q}$ and a vector of prices $\mathbf{p}$, $\mathbf{q}^\top\mathbf{p}$ is the value of the
holdings. Same operation, different meaning.

```python
total = 0.0
for j in range(len(w)):
    total += w[j] * r[j]      # by hand: one product per ticker
r_p = w @ r                   # the same number, from NumPy
```

## Length: norms

A vector's **Euclidean norm** is its length, $\|\mathbf{v}\|_2 = \sqrt{\mathbf{v}^\top\mathbf{v}}$; its **1-norm** adds up
absolute values, $\|\mathbf{v}\|_1 = \sum_j |v_j|$. Both have a meaning for a portfolio:

| Quantity | Formula | Meaning |
|---|---|---|
| effective number of holdings | $1 / \|\mathbf{w}\|_2^2 = 1 / \sum_j w_j^2$ | equals $n$ for equal weights, 1 for a single name |
| active share against a benchmark $\mathbf{b}$ | $\tfrac{1}{2}\|\mathbf{w} - \mathbf{b}\|_1$ | 0 for a copy of the benchmark, 1 for no overlap |
| distance between two portfolios | $\|\mathbf{w} - \mathbf{u}\|_2$ | how far apart two weight vectors are |

A portfolio of twenty names with two of them at 30% each has an effective number of holdings of about five.
Counting names hides that; the norm does not.

## Matrices: tables and maps

A **matrix** is a rectangular table of numbers, bold and upper case. Two run through this module:

- the **returns matrix** $\mathbf{X}$, shape $T \times n$: one row per day, one column per asset, so $X_{tj}$ is
  asset $j$'s return on day $t$, and row $t$ is that day's return vector $\mathbf{r}_t$ laid on its side;
- the **weights matrix** $\mathbf{W}$, shape $m \times n$: one row per portfolio, so row $i$ is account $i$'s
  weight vector.

A matrix is also a **map** from one kind of vector to another. $\mathbf{W}$ takes a vector of ticker returns
(length $n$) to a vector of account returns (length $m$):

$$
\mathbf{W}\mathbf{r} = \begin{bmatrix} \mathbf{w}_1^\top\mathbf{r} \\ \vdots \\ \mathbf{w}_m^\top\mathbf{r} \end{bmatrix}
= r_1 \mathbf{W}_{:,1} + r_2 \mathbf{W}_{:,2} + \cdots + r_n \mathbf{W}_{:,n}
$$

Read across, entry $i$ is the dot product of row $i$ with $\mathbf{r}$. Read down, the result is a
**combination of the columns** of $\mathbf{W}$, each column scaled by its ticker's return. Shapes must agree on
the inside: `(m, n) @ (n,)` gives `(m,)`. In NumPy, `W @ r` does it in one step; `W * r` only multiplies
element by element (broadcasting from A3.2) and leaves the sum across each row to you.

## Linear combinations and span

A **linear combination** of vectors scales each and adds: $c_1\mathbf{a} + c_2\mathbf{b}$. A client who is 60% in
model portfolio $\mathbf{a}$ and 40% in model $\mathbf{b}$ holds the weight vector $0.6\,\mathbf{a} + 0.4\,\mathbf{b}$.
Because the dot product is **linear**,

$$
(0.6\,\mathbf{a} + 0.4\,\mathbf{b})^\top\mathbf{r} = 0.6\,\mathbf{a}^\top\mathbf{r} + 0.4\,\mathbf{b}^\top\mathbf{r}
$$

so the blend's return is the same blend of the models' returns. The **span** of a set of vectors is
everything their combinations can reach. Two model portfolios over three assets span a plane: some targets
lie on it and most do not.

Stress scenarios are combinations too. Write $\mathbf{S}$ for the $n \times k$ matrix with $S_{js} = 1$ when ticker
$j$ is in sector $s$. A vector of sector shocks $\mathbf{s}$ becomes a return for every ticker as
$\mathbf{S}\mathbf{s} = \sum_s s_s \mathbf{S}_{:,s}$, a combination of sector columns, and every account's return under
the scenario is $\mathbf{W}(\mathbf{S}\mathbf{s})$: two matrix-vector products, applied in turn.

## What a professional adds

A weight vector is a snapshot. The weights that earn a day's return are those at the **start** of the day,
and today's holdings applied to an earlier day give what those positions would have earned, not what the
account earned if it traded in between. A vector also carries no units: a dollar account and a rand
account can share a calculation of returns, but their money cannot be added without converting it first.
