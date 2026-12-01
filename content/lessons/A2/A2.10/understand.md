# Profiling and optimisation: measure first

The nightly valuation takes four hours, and the firm has three explanations for it: the custodian's file, the
currency conversion, and the age of the machine. Each is plausible. None has been measured. Optimising on a
hunch has a predictable result: a week spent making fast code faster, and a job that still finishes after
the advisers arrive. The discipline of this lesson fits on one line. **Measure. Change one thing. Measure
again. Check that the answer did not change.**

## A stopwatch you can trust

```python
import time

start = time.perf_counter()
totals = value_book(positions, prices)
elapsed = time.perf_counter() - start      # seconds, as a float
```

`time.perf_counter()` is a high-resolution clock made for intervals: only the difference between two
readings means anything. One reading is not enough, because the machine is always doing something else as
well. Run the code several times and keep the **minimum**. Interference only ever adds time, so the fastest
run is the nearest to what the code itself costs. The `timeit` module does the repetition for you:

```python
import timeit

timeit.timeit(lambda: value_book(positions, prices), number=5)                  # total seconds for 5 calls
min(timeit.repeat(lambda: value_book(positions, prices), number=1, repeat=5))   # the best single call
```

## Where the time goes

A stopwatch says how long. A **profiler** says where. `cProfile` records every function call while your
code runs, inside the same process:

```python
import cProfile
import pstats

profiler = cProfile.Profile()
profiler.enable()
value_book(positions, prices)
profiler.disable()
pstats.Stats(profiler).sort_stats("tottime").print_stats(5)
```

The report, with its per-call columns left out here, looks like this:

```
   ncalls  tottime  cumtime  filename:lineno(function)
    12000   39.800   39.800  nightly.py:14(find_price)
    12000    0.610    0.610  nightly.py:31(to_base_currency)
        1    0.410   41.020  nightly.py:22(value_book)
```

| Column | Meaning |
|---|---|
| `ncalls` | how many times the function was called |
| `tottime` | seconds spent in the function's **own** lines |
| `cumtime` | own time plus the time of everything it called |

The largest `cumtime` always belongs to the outermost function, because it calls everything; that tells you
nothing. The **hot spot** is where `tottime` piles up: here, `find_price`. To use the same figures in code,
`pstats.Stats(profiler).get_stats_profile().func_profiles` is a dict from function name to a record with
`.ncalls`, `.tottime` and `.cumtime`, the times rounded to the millisecond.

A profiler slows down the code it watches, and slows code made of many small calls the most. Use it to
learn *where*. Use the stopwatch to say *how much*.

## The first lever: how the work grows

`find_price` reads down a list until it meets the ticker. Once, that is nothing. Inside a loop it multiplies.

| Operation | Cost as the collection grows | With 6,000 prices |
|---|---|---|
| `x in a_list`, `a_list.index(x)`, a hand-written scan | in proportion to its length: $O(n)$ | about 3,000 comparisons |
| `x in a_set`, `a_dict[x]` | roughly constant: $O(1)$ | one hash lookup |

Twelve thousand positions, each scanning 6,000 prices, is some 36 million comparisons: $O(n \times m)$. Build
`price_of = dict(prices)` once, for the cost of a single pass, and the same job is 12,000 lookups. No tuning
of the scan can compete with not scanning. Complexity comes first because it decides what happens when 30
portfolios become 300.

## The second lever: do not repeat work

If a loop recomputes something that does not change, compute it once, before the loop. If a pure function
(A2.5) is called again and again with the same arguments, let it remember its answers (A2.6):

```python
from functools import lru_cache

@lru_cache(maxsize=None)
def fx_rate(currency):
    ...
```

A cache trades memory for time. Everything it remembers stays alive (A2.9), its arguments must be hashable,
and it is correct only while the answer depends on nothing but the arguments. A rate cached yesterday is
yesterday's rate.

## Keep the hot path readable

Once the algorithm is right, prefer the built-ins that do their looping in C, such as `sum`, `min`, `sorted`,
`dict`, comprehensions and the generator pipelines of A2.7, to hand-written index arithmetic. They are
usually faster and clearer at once. Then stop, unless a new measurement says otherwise.

How much can a fix be worth? If one function takes a fraction $p$ of the run time and you make it $s$ times
faster, the whole job speeds up by

$$\text{speed-up} = \frac{1}{(1 - p) + p / s}$$

Make something that is 5% of the run infinitely fast and the job gains 5%. Make the 92% ten times faster
and the job takes under a fifth of the time. After every fix the profile changes, and what was second is
now first. Measure again.

## Same answer, or it is not an optimisation

Keep the old implementation and compare its output with the new one on realistic data before you time
anything. A faster function that returns different numbers is a bug with good performance.

Then report the result honestly: a ratio, the size of input it was measured on, and the machine. "About 150
times faster on 2,000 positions" is a measurement. "It will finish by six" is a forecast about a different
book on a different night, and should be offered as one.
