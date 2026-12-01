# Closures and functional tools

Research has forty-three screening functions. Each is the same comparison with a different field and a
different number, and every new combination ("quality and cheap but not indebted") becomes one more. The
cure is to stop writing rules and start **building** them: functions that make functions, each carrying
its own settings.

## Functions that return functions

In A1.5 you passed a function *into* `sorted`. A function can also be *returned*:

```python
def at_most_pe(limit):
    def rule(company):
        return company["pe"] is not None and company["pe"] <= limit
    return rule

cheap = at_most_pe(15)
very_cheap = at_most_pe(10)
cheap({"ticker": "FNM", "pe": 14.2})        # True
very_cheap({"ticker": "FNM", "pe": 14.2})   # False
```

`rule` uses `limit`, which is not one of its own parameters: it belongs to the call of `at_most_pe` that
created it. Python keeps that variable alive for as long as `rule` exists. A function together with the
variables it remembers from where it was defined is a **closure**. Every call of the factory creates a
fresh `limit`, so `cheap` and `very_cheap` cannot interfere with each other.

## A closure captures the variable, not the value

```python
screens = []
for limit in [10, 15, 20]:
    screens.append(lambda company: company["pe"] <= limit)

screens[0]({"pe": 18.0})    # True: the "limit 10" screen passes a P/E of 18
```

There is one variable called `limit`, and all three lambdas look it up **when they are called**. By then
the loop has left it at 20. This is the late-binding trap, and it built Tobias three identical screens.
The cure is to give each function a variable of its own, which is exactly what a factory call does:

```python
screens = [at_most_pe(limit) for limit in [10, 15, 20]]
```

The same holds for objects. A closure that captured a list or a dict sees every later change made to it.
If a rule must stay as it was built, copy what it needs at build time.

## State that survives between calls: `nonlocal`

A closure can read an enclosing variable freely. Assigning to one is different, because assignment inside
a function normally creates a new local variable (A1.5). `nonlocal` says which variable you mean:

```python
def make_tally():
    total = 0.0
    def add(amount):
        nonlocal total       # assign to make_tally's total, not a new local one
        total += amount
        return total
    return add

fees = make_tally()
fees(1_200.0)    # 1200.0
fees(800.0)      # 2000.0
```

Without the `nonlocal` line, `total += amount` raises `UnboundLocalError`.

## Combining rules

A rule is any function that takes a company and returns `True` or `False`. A function that takes or
returns other functions is a **higher-order function**, and that is how blocks become screens:

```python
def either(first, second):
    def rule(company):
        return first(company) or second(company)
    return rule

value_or_income = either(cheap, lambda company: company["dividend_yield"] >= 0.04)
```

The result is itself a rule, so it can be handed to anything that accepts a rule, including `either`.
A `lambda` is a rule too: use one where the rule is needed once and has no setting worth naming.

## `map`, `filter`, `reduce`, and when a comprehension is better

| Tool | Does | Comprehension |
|---|---|---|
| `map(f, items)` | applies `f` to every item | `[f(x) for x in items]` |
| `filter(rule, items)` | keeps the items for which `rule(item)` is true | `[x for x in items if rule(x)]` |
| `functools.reduce(f, items, start)` | folds the items into one value: `f(f(f(start, a), b), c)` | none: a loop with an accumulator |

`map` and `filter` return lazy objects that produce their values once, on demand; wrap them in `list()`
to see them. Prefer the comprehension whenever you would have to write a `lambda`. Use `map` or `filter`
when the function already has a name: `filter(cheap, universe)` reads as the sentence it is.

Most folds already have a name: `sum`, `max`, `any` (is at least one item true?) and `all` (is every item
true?). Keep `reduce` for those that do not, such as compounding:

```python
from functools import reduce
growth = reduce(lambda total, r: total * (1 + r), [0.10, -0.05, 0.20], 1.0)   # about 1.254
```

## `functools.partial`: fixing arguments in advance

```python
from functools import partial

def management_fee(value, rate, minimum):
    """Annual fee in the currency of `value`; `rate` is a decimal per year."""
    return max(value * rate, minimum)

hartwell_fee = partial(management_fee, rate=0.0085, minimum=20_000.0)
hartwell_fee(4_000_000)     # 34000.0
```

`partial` returns a new function with some arguments already filled in. It stores the *values* it is given
at that moment, so a loop of `partial` calls is immune to late binding. Use it when the general function
already exists; write a closure when there is logic to add.

## Pure functions

A function is **pure** when its result depends only on its arguments and it changes nothing outside
itself. A call can then be replaced by its result without altering the program (referential
transparency), and a test is one line with no setup:

```python
assert management_fee(1_000_000, 0.01, 500.0) == 10_000.0
```

`cheap` is pure: its limit is fixed for life. `fees` is not: the same argument gives a different answer
on every call, by design. A function that reads a module-level variable, edits the dict it was handed or
adds to a running total is impure by accident, and the symptom is always the same: run it twice, or in a
different order, and the answer changes. Keep state rare, small and visible.

One caution that these tools make more pressing, not less. When a screen costs one line, it is tempting
to build forty and keep the one that would have picked last year's winners. A screen describes the
companies that pass it today. Whether they go on to do well is a separate question, and trying screens
until one looks good is a reliable way to answer it wrongly.
