# Iterators and generators: streaming a decade of prices

The vendor's ten-year tick file is 38 GB. The machine under your desk has 16 GB of memory. Dev's
`handle.readlines()` asked Python to build a list of every line before looking at the first, and the shared
drive stopped answering. Yet nothing Naledi or Tobias wants needs the whole file at once. An average price,
a daily bar, a drawdown: each can be built **one record at a time**, by code that never holds more than the
record it is working on.

## What `for` really does

`for price in prices:` works on lists, dicts, strings and files because the loop does not care what
`prices` is. It makes two requests, and anything that answers them can be looped over:

```python
closes = [101.5, 102.0, 99.8]
cursor = iter(closes)     # ask the iterable for an iterator
next(cursor)              # 101.5
next(cursor)              # 102.0
next(cursor)              # 99.8
next(cursor)              # raises StopIteration: nothing left
```

An **iterable** is anything `iter()` accepts: it has an `__iter__` method that returns an iterator. An
**iterator** is the object that remembers the position: its `__next__` returns the next item or raises
`StopIteration`, and its own `__iter__` returns itself. A `for` loop calls `iter()` once, then `next()`
until `StopIteration`, which it absorbs. `next(cursor, None)` returns a default instead of raising, and is
the form to use inside a generator, where an escaping `StopIteration` becomes a `RuntimeError`.

A list is iterable but is not an iterator: every loop gets a fresh iterator and starts again. An iterator is
used up as it goes. An open file is an iterator over its lines, which is why `for line in handle:` reads a
line at a time. Any class can join in:

```python
class Quarters:
    """Iterate over the quarters of a year: 1, 2, 3, 4."""

    def __init__(self):
        self.quarter = 0

    def __iter__(self):
        return self

    def __next__(self):
        if self.quarter == 4:
            raise StopIteration
        self.quarter += 1
        return self.quarter
```

## Generator functions

Writing `__next__` by hand is rarely necessary. A function that contains `yield` is a **generator
function**: calling it runs none of its body and returns an iterator. Each `next()` runs the body as far as
the next `yield`, hands over that value and freezes, local variables and all, until asked again. Reaching
the end, or a `return`, raises `StopIteration`.

```python
def read_ticks(path):
    with open(path, newline="") as handle:
        for row in csv.DictReader(handle):
            yield {"ticker": row["ticker"], "price": float(row["price"])}

ticks = read_ticks("ticks.csv")    # nothing has been read
first = next(ticks)                # one line read, one record built
```

Because its locals survive between yields, a generator is the accumulator pattern from A1.4 with the
results handed out as they form:

```python
def running_peak(prices):
    peak = None
    for price in prices:
        if peak is None or price > peak:
            peak = price
        yield peak
```

`yield from other` yields everything another iterable produces. A class whose `__iter__` is written with
`yield` hands out a fresh generator on every loop, so it can be read twice.

## Generator expressions

A comprehension in round brackets builds nothing. It is a generator:

```python
sizes = [tick["size"] for tick in ticks]       # every size, in memory at once
total = sum(tick["size"] for tick in ticks)    # one size at a time, then discarded
```

## Lazy, and single-pass

| | list | generator |
|---|---|---|
| memory held | every item | one item |
| `len()`, indexing, slicing | yes | no |
| loop over it twice | yes | **no: the second loop gets nothing** |
| the work happens | when it is built | when it is consumed |

The third row is a bug you will write at least once. An exhausted generator does not complain; it yields
nothing, and the sum of nothing is zero.

## `itertools`: ready-made stages

| Tool | Gives |
|---|---|
| `islice(items, 5)` | the first five, taking no more than five from the source |
| `chain(first, second)` | one stream after another; `chain.from_iterable(streams)` takes an iterable of them |
| `pairwise(items)` | `(a, b), (b, c), (c, d)`: neighbours, as a return needs |
| `accumulate(items)` | running totals; `accumulate(items, max)` is the running peak |
| `groupby(items, key)` | a `(key, group)` pair for each **run of neighbours** that share a key |

`groupby` never looks back. `groupby(["HLX", "ORB", "HLX"])` makes three groups, not two, so the data must
already be ordered by the key. Ticks arrive in time order, which means they are already grouped by day and
are not grouped by ticker. Each `group` is itself a lazy iterator, valid only until you ask for the next.

## A pipeline

Stages connect by handing one iterator to the next:

```python
ticks = read_ticks("ticks.csv")
hlx = (tick for tick in ticks if tick["ticker"] == "HLX")
traded = sum(tick["price"] * tick["size"] for tick in hlx)
```

Nothing is read until `sum` asks. Then each record is pulled through every stage and dropped before the
next is read, so peak memory does not depend on the length of the file. `tracemalloc` measures it:

```python
tracemalloc.start()
run_pipeline()
current, peak = tracemalloc.get_traced_memory()    # both in bytes
tracemalloc.stop()
```

## What laziness costs

Errors arrive late: a malformed line raises when it is reached, perhaps an hour into the run and far from
the line that built the pipeline. A generator that opened a file keeps it open until it finishes, which is
the subject of A2.8. And some questions cannot be streamed at all: a median or a sort needs every value.
The professional habit is to stream what is too large to hold, the ticks, and to hold what is small: ten
years of daily closes is about 2,500 numbers.
