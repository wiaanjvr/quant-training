# Vectorisation and broadcasting

Tobias's notebook computes every drawdown one price at a time: two nested loops, 46,980 trips through the
Python interpreter, and a pause every time he changes a threshold. Each trip reads a number, wraps it in a
Python object, checks its type and works out what `/` means for it. NumPy does the same arithmetic in one
compiled loop over a block of memory. This lesson is about writing calculations so that NumPy runs the
loop, and about how it lines up arrays whose shapes differ.

## Vectorisation: let NumPy run the loop

```python
# one price at a time
growth = np.zeros(closes.shape)
for t in range(closes.shape[0]):
    for j in range(closes.shape[1]):
        growth[t, j] = 100 * closes[t, j] / closes[0, j]

# the whole array at once
growth = 100 * closes / closes[0]
```

Both give every ticker's growth of 100 since the first day. The second is one line, has no indexes to get
wrong, and on the firm's price matrix runs dozens of times faster; the gap widens as arrays grow. Measure
rather than guess:

```python
import time

start = time.perf_counter()
growth = 100 * closes / closes[0]
seconds = time.perf_counter() - start
```

## Broadcasting: how shapes line up

`closes / closes[0]` divides a `(783, 60)` matrix by a `(60,)` row. NumPy's **broadcasting rules** say
when two shapes can be combined:

1. Line the shapes up from the **right**.
2. Two sizes are compatible if they are **equal**, or if **one of them is 1**.
3. A shape with fewer dimensions is padded with 1s **on the left**.

The result takes the larger size in each position, and a size of 1 is reused along that axis without
copying anything.

| `a` | `b` | lined up | result |
|---|---|---|---|
| `(783, 60)` | `(60,)` | `(783, 60)` with `(1, 60)` | `(783, 60)`: `b` reused for every day |
| `(782, 60)` | `(782, 1)` | sizes 60 and 1 | `(782, 60)`: `b` reused for every ticker |
| `(782, 60)` | `(782,)` | `(782, 60)` with `(1, 782)` | **error**: 60 and 782 |
| `(60, 60)` | `(60,)` | `(60, 60)` with `(1, 60)` | `(60, 60)`, along the **rows**, silently |

So a value **per ticker**, shape `(n,)`, combines with a `(T, n)` matrix directly. A value **per day**,
shape `(T,)`, does not: it has to become a column, `(T, 1)`, first:

```python
daily_mean = returns.mean(axis=1, keepdims=True)   # (782, 1) instead of (782,)
relative = returns - daily_mean                    # each return minus that day's average
same = returns - returns.mean(axis=1)[:, None]     # [:, None] adds an axis of size 1
```

The last row of the table is the dangerous one. When the number of days happens to equal the number of
tickers, a per-day array lines up with the tickers instead and nothing complains. Give per-day values an
explicit column shape every time, not only when NumPy objects.

## Portfolio weights against a returns matrix

With weights $w_j$ that sum to one and returns $R_{t,j}$, the portfolio's return on day $t$ is

$$r_t = \sum_j w_j R_{t,j}$$

```python
weights = np.array([0.25, 0.10, 0.15, 0.20, 0.15, 0.15])   # (6,): one per ticker
daily = (returns * weights).sum(axis=1)                    # (782, 6) * (6,), then across the tickers
```

A list meeting an array in arithmetic is converted on the spot, but a list compared with a number is not
(`[0.25, 0.0] == 0` is simply `False`), so convert weights that may arrive as a list with
`np.asarray(weights)`, which leaves an array as it is.

Using the same weights every day assumes the portfolio is **rebalanced** back to them at every close.
A portfolio that is bought once and **held** lets its weights drift as prices move. Its value is each
starting allocation grown by its own share price:

$$V_t = V_0 \sum_j w_j \frac{P_{t,j}}{P_{0,j}}$$

```python
held = start_value * (closes / closes[0] * weights).sum(axis=1)   # (783,)
```

## Accumulators without the loop

The running totals of A1.4 have whole-array versions that work along an axis:

| loop | NumPy |
|---|---|
| `total += x` | `np.cumsum(x, axis=0)` |
| `value *= 1 + r` | `np.cumprod(1 + r, axis=0)` |
| `peak = max(peak, price)` | `np.maximum.accumulate(prices, axis=0)` |

Returns compound, so a value path is a running **product** of growth factors, never a running sum of
returns:

$$V_t = V_0 \prod_{s=1}^{t} (1 + r_s)$$

```python
path = start_value * np.cumprod(1 + daily)        # the value after each day: 782 values
path = np.concatenate(([start_value], path))      # with the starting value in front: 783
drawdowns = closes / np.maximum.accumulate(closes, axis=0) - 1
```

`np.concatenate` joins arrays end to end, along axis 0 unless told otherwise; for a matrix with one column
per path, `np.ones((1, paths))` is the starting row to put on top. Including the starting value matters
for a drawdown: a fall on the very first day is a fall from where the client started.

## Reproducible random numbers

Simulated returns let you ask how often something could happen, not only whether it did. NumPy's
**Generator** produces them:

```python
rng = np.random.default_rng(20261130)                  # the seed
simulated = rng.normal(0.0003, 0.012, size=(261, 1000))   # 261 days of 1,000 paths
```

`rng.normal(mean, sd, size)` draws from a normal distribution. The same seed gives the same numbers, on
the same version of NumPy, every time, and each draw moves the generator on, so the **seed, the order of
the draws and their shapes** together decide the result. `size=(1000, 261)` lays the same stream out row
by row in a different arrangement, so every path receives different returns. Use a Generator of your own
rather than the old global `np.random.seed`, which any other code drawing numbers can disturb.

For a firm this is an **audit trail**. A figure in a committee paper has to be reproducible by the person
who checks it, so record the seed beside the result.

## What a professional adds

A seed makes a result reproducible, not reliable. A thousand simulated paths are one sample, and another
seed gives a slightly different answer. Running seeds until one gives a pleasing number is the
simulation version of cherry-picking. And vectorised code is fast at being wrong as well as at being
right: a broadcast that runs is not necessarily a broadcast along the axis you meant, so check shapes.
