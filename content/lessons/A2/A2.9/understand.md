# Memory and the cost of objects

Naledi trimmed one client's portfolio and four portfolios changed. Dev's price history has the machine
swapping by August. Both come from the same wrong picture of what a variable is. A Python name is not a box
that holds a value. It is a label tied to an **object**, and an object has an identity, a lifetime and a cost.

## Names are references

```python
balanced = ["HLX", "ORB", "VHG"]
okafor = balanced          # a second name for the same list
okafor.append("KDR")
print(balanced)            # ['HLX', 'ORB', 'VHG', 'KDR']
```

Assignment never copies. `okafor = balanced` ties a second label to one list, so a change made through
either name is seen through both. Passing an argument to a function does exactly the same thing.

| Question | Ask it with | True when |
|---|---|---|
| Same contents? | `a == b` | the values are equal, in one object or two |
| Same object? | `a is b` | there is one object with two names (`id(a) == id(b)`) |

Sharing only bites when the object is **mutable**: a list, a dict, most instances. A string, a number, a
tuple of those or a frozen dataclass (A2.3) cannot change, so sharing one is safe and costs nothing.

## Copies, and how deep they go

```python
import copy

model = {"name": "Balanced", "holdings": [{"ticker": "HLX", "weight": 0.40}]}
shallow = dict(model)          # also model.copy(), list(x), x[:], copy.copy(x)
deep = copy.deepcopy(model)

shallow["holdings"] is model["holdings"]    # True: a new outer dict, the same inner list
deep["holdings"] is model["holdings"]       # False: new objects all the way down
```

A **shallow copy** builds one new container and fills it with references to the same inner objects. A **deep
copy** copies everything reachable. One subtlety: `deepcopy` reproduces the shape of what it is given, so two
names that shared a list inside the original share one new list inside the copy. To separate clients from
each other, copy each client's portfolio on its own.

## When an object is freed

Every object carries a count of the references to it. When the count reaches zero, CPython frees the object
at once.

```python
snapshot = load_month_end()
backup = snapshot
del snapshot       # removes a name; the object lives on through `backup`
backup = None      # the last reference has gone, and the memory is released now
```

`del` deletes a name, not an object. Memory comes back when the *last* reference disappears: a name is
rebound, a function returns, an item leaves a list. The usual leak is therefore a container that outlives
its purpose, such as a list of every scenario ever built or a cache that only grows. Objects that refer to
each other in a loop never reach zero; a separate **cyclic garbage collector** (the `gc` module) finds and
frees those from time to time. You rarely need to call it. You do need to know that memory is held by
whatever still points at it.

## What an object costs

Every Python value is a full object with a header, so small values are not small. Indicative figures for
CPython 3.12 on a 64-bit machine:

| Object | Bytes |
|---|---|
| a `float` | 24 |
| a small `int` | 28 |
| each position in a list | 8: a reference, not the value |
| one bar as a dict with four keys | about 184, plus its four values |
| the same bar as an ordinary instance | about 96, plus its values |
| the same bar with `__slots__` | about 64, plus its values |
| one price in `array("d")` | 8 |

`sys.getsizeof(x)` reports the object's own block and nothing it refers to. For a list that block is the
references: a million floats report about 8 MB while the floats themselves occupy another 24 MB. It
understates every container. To see what code really allocates, ask `tracemalloc`, which you met in A2.7:

```python
import tracemalloc

tracemalloc.start()
bars = load_bars()
current, peak = tracemalloc.get_traced_memory()    # bytes held now, and the high-water mark
tracemalloc.stop()
```

## Cheaper shapes

**`__slots__`** declares an instance's attributes in advance, so Python stores them in fixed positions and
gives the instance no `__dict__`:

```python
class Bar:
    __slots__ = ("ticker", "minute", "close", "volume")

    def __init__(self, ticker, minute, close, volume):
        self.ticker = ticker
        self.minute = minute
        self.close = close
        self.volume = volume
```

The price is flexibility: assigning any attribute that was not declared raises `AttributeError`.
`@dataclass(slots=True)` writes the same class for you, and `@dataclass(frozen=True, slots=True)` gives a
record that is both compact and safe to share.

**Arrays** go further. `array("d", closes)`, from the standard library's `array` module, stores raw 8-byte
doubles side by side with no object per value: a quarter of the cost of a list of floats. It holds one
numeric type and nothing else.

**Generators** (A2.7) are the cheapest of all. A pipeline that reads a bar, uses it and lets it go holds
one bar at a time, however long the file.

For the twenty million bars Research wants, that is roughly 7 GB as dicts, 4.5 GB as slotted objects, half a
gigabyte as three typed columns, and a few kilobytes as a stream. Notice how little `__slots__` buys once
each bar's values are counted, and how much the change of shape does.

## The caveat

Each of these shapes pays for its memory with something else: slots with flexibility, arrays with
convenience, a stream with the ability to look twice. Forty client records need none of them. Measure
first, with `tracemalloc` and a realistic number of records, and reshape only what the measurement shows to
be expensive. Treat every figure on this page as indicative too: object sizes change between Python
versions, which is one more reason to measure instead of trusting a table.
