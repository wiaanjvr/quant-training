# Decorators: adding behaviour without touching the function

Ingrid wants to know which analytics ran, with what inputs, and how long they took. There are forty
analytics. Pasting the same eight lines into each is forty edits to code that works, and forty copies to
keep in step afterwards. A **decorator** adds the behaviour from the outside, once.

## A function in, a function out

You have been using decorators since A2.2: `@property`, `@dataclass`. In A2.5 you wrote factories that
return closures. A decorator is such a factory whose argument is a function:

```python
def announced(func):
    def wrapper(*args, **kwargs):
        print("calling", func.__name__)
        return func(*args, **kwargs)
    return wrapper

def position_value(shares, price):
    return shares * price

position_value = announced(position_value)   # the name now refers to wrapper
```

`wrapper` is a closure over `func`. The `@` syntax is that last assignment, written where it cannot be
forgotten:

```python
@announced
def position_value(shares, price):
    return shares * price
```

A wrapper has to work for *any* function, so it accepts any arguments. `*args` collects the positional
arguments into a tuple and `**kwargs` collects the keyword arguments into a dict; the same stars unpack
them again in `func(*args, **kwargs)`. The classic mistake is to forget `return`, after which every
decorated function returns `None`.

## `functools.wraps`: keep the function's identity

After decoration, `position_value.__name__` is `'wrapper'` and its docstring is gone, because the name
now points at the inner function. An audit trail that says "wrapper ran" forty times is useless. One line
repairs it:

```python
import functools

def announced(func):
    @functools.wraps(func)            # copy func's name and docstring onto wrapper
    def wrapper(*args, **kwargs):
        print("calling", func.__name__)
        return func(*args, **kwargs)
    return wrapper
```

Use it on every wrapper you write. It also keeps the original reachable as `wrapper.__wrapped__`.

## Exceptions pass through

If `func` raises, the exception travels up through the wrapper to the caller, which is what you want: a
decorator should not hide a failure. To do something *after* the call whether it succeeded or not, use
`try`/`finally`. The `finally` block runs on a normal return and on an exception alike, and the exception
then carries on:

```python
def wrapper(*args, **kwargs):
    print("start", func.__name__)
    try:
        return func(*args, **kwargs)
    finally:
        print("end", func.__name__)
```

For timing, `time.perf_counter()` reads a clock in seconds; elapsed time is the difference between two
readings.

## Decorators with arguments

To give a decorator settings, add a layer: a function that takes the settings and returns the decorator.

```python
def warn_if_slower_than(limit_s):            # 1. takes the settings
    def decorator(func):                     # 2. takes the function
        @functools.wraps(func)
        def wrapper(*args, **kwargs):        # 3. takes the call
            started = time.perf_counter()
            result = func(*args, **kwargs)
            if time.perf_counter() - started > limit_s:
                print(func.__name__, "took longer than", limit_s, "s")
            return result
        return wrapper
    return decorator

@warn_if_slower_than(0.5)
def scenario_value(portfolio, shock): ...
```

`warn_if_slower_than(0.5)` is *called* first; what it returns is the decorator that is then applied.
Where a variable is created decides who shares it. One created in layer 1 belongs to that call of
`warn_if_slower_than`, and is shared by every function its decorator is applied to. One created in
layer 2 belongs to a single decorated function.

## Stacking

```python
@announced
@warn_if_slower_than(0.5)
def scenario_value(portfolio, shock): ...
```

This is `announced(warn_if_slower_than(0.5)(scenario_value))`. Decorators are applied from the bottom up,
so the top one is outermost: its wrapper starts first and finishes last. Order is a decision. Without
`wraps` on the inner wrapper, the outer decorator would be announcing a function called `wrapper`.

## Memoisation with `lru_cache`

Memoising a function means remembering its result for each set of arguments and handing that back on a
repeat, without running the body:

```python
@functools.lru_cache(maxsize=None)
def discount_factor(rate, years):
    return 1 / (1 + rate) ** years

discount_factor(0.05, 10)        # computed: a miss
discount_factor(0.05, 10)        # remembered: a hit, the body does not run
discount_factor.cache_info()     # CacheInfo(hits=1, misses=1, maxsize=None, currsize=1)
discount_factor.cache_clear()    # forget everything
```

`maxsize=None` keeps every result; a number keeps only that many of the most recently used. The arguments
are the lookup key, so they must be hashable: a tuple of cash flows works, a list raises `TypeError`. A
call that raises is not remembered. And because a decorator is only a function, a cached version can be
built by hand: `fast = functools.lru_cache(maxsize=None)(slow)`.

### When caching is wrong

A cache answers "what did this return last time?". That is the right answer only for a **pure** function
(A2.5).

| Function | Cache it? | Why |
|---|---|---|
| `discount_factor(rate, years)` | yes | same arguments, same answer, always |
| `closing_price(ticker, date)` for a past date | yes, with care | history is fixed until the vendor corrects it; then clear the cache |
| `latest_price(ticker)` | **no** | the answer changes while the arguments do not |
| `record_trade(trade)` | **no** | its purpose is a side effect, which a cached call skips |

A stale price from a cache looks exactly like a fresh one: no error, no warning, a plausible number.
Stacking matters here too. A cache placed above an audit decorator answers repeats before the audit ever
sees them.

Two cautions a professional would add. A decorator hides behaviour behind one line, so its name must say
what it does and its effect must not surprise. And one timing is an anecdote, not a measurement: the same
call can take twice as long a second later for reasons that have nothing to do with your code. A2.10
measures properly.
