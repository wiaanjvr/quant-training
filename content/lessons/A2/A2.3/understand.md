# Type hints and dataclasses: self-documenting records

This morning a function that expected a weight of `0.05` was handed the text `"5%"`. A helper upstream
stripped the sign and converted the rest to `5.0`, and the rebalancing sheet proposed an order one hundred
times too large. The arithmetic was correct. The fault was that the function never said what a weight
**is**, and that the trade it produced was a dictionary anyone could edit afterwards. This lesson fixes
both: signatures that state what they accept, and records that say what they hold and cannot be changed.

## Type hints: say what you accept

```python
def target_value(portfolio_value: float, weight: float) -> float:
    """Value a holding should have. `weight` is a decimal: 0.05 means 5%."""
    return portfolio_value * weight
```

Each parameter is followed by `: type`, and `-> type` states what comes back. A hint of `float` also admits
an `int`. The same notation describes collections and special cases:

```python
prices: list[float]                 # a list of floats
weights: dict[str, float]           # text keys to floats, such as ticker to weight
pair: tuple[str, float]             # exactly a string, then a float
dividend_yield: float | None        # a float, or None when the value is missing
side: Literal["BUY", "SELL"]        # one of exactly these values (from typing import Literal)
```

Older code writes `float | None` as `Optional[float]`. Neither makes an argument optional: only a default
value does that. They say that `None` is a legitimate value which the code promises to handle.

### What hints do not do

Python does not check hints when the code runs:

```python
target_value(2, "5%")    # '5%5%'   no error: an int times a string repeats the string
```

Hints are read by people, by your editor, and by **static checkers** such as mypy and pyright, which examine
code without running it and would reject that call. Code can read them too, with
`typing.get_type_hints(target_value)`. But a value that arrives while the program runs, from a file or a
spreadsheet, never passes in front of a static checker. If a wrong value must be stopped, something has to
check it when it arrives: the `isinstance(weight, (int, float))` test of A2.1 and the `raise` of A1.6. By
convention the wrong kind of value raises `TypeError`, and the right kind with an impossible value raises
`ValueError`. A hint is a promise. A check is a guard.

## Dataclasses: records that describe themselves

In A2.1 you wrote `__init__`, `__repr__` and `__eq__` by hand. For a class whose job is to hold data,
`@dataclass` writes all three from the annotated fields:

```python
from dataclasses import dataclass, field, replace

@dataclass
class Fill:
    ticker: str
    quantity: int
    price: float
    currency: str = "USD"                          # defaults come last, as with parameters
    tags: list[str] = field(default_factory=list)  # a fresh list for every Fill

Fill("HLX", 100, 41.5)
# Fill(ticker='HLX', quantity=100, price=41.5, currency='USD', tags=[])
Fill("HLX", 100, 41.5) == Fill("HLX", 100, 41.5)   # True: compared field by field
```

Writing `tags: list[str] = []` raises a `ValueError` as soon as the class is defined. It is the
mutable-default trap of A1.5, and a dataclass will not let you fall into it. `default_factory` names a
function that is called to build a new default for each instance: `list`, or `dict` for a dict, which keeps
its keys in the order they were added.

A dataclass is still an ordinary class, so methods and properties work as before. A value that can be
calculated from the fields should be a property, not a stored field that can drift out of step:

```python
    @property
    def notional(self) -> float:
        return self.quantity * self.price
```

### Validation with `__post_init__`

The generated `__init__` only stores what it is given: `Fill("HLX", "100", -41.5)` is accepted. If the class
has a method called `__post_init__`, it runs straight afterwards. That is where a record refuses to exist
in an impossible state:

```python
    def __post_init__(self) -> None:
        if self.price <= 0:
            raise ValueError(f"price must be above zero, got {self.price}")
```

### Frozen records

```python
@dataclass(frozen=True)
class Trade:
    ticker: str
    quantity: int
    price: float

trade = Trade("HLX", 100, 41.5)
trade.quantity = 150                     # FrozenInstanceError
amended = replace(trade, quantity=150)   # a new Trade; `trade` is untouched
```

A trade or a price observation is a **fact about the past**. Facts are not edited; they are superseded. With
a frozen record a correction is a second record, so the before and the after both exist, and that pair is
an audit trail. `replace` builds the new record through `__init__`, so `__post_init__` checks it again: a
correction cannot smuggle in a negative price. A frozen dataclass can also sit in a set or serve as a dict
key, which lifts the restriction you met in A2.1 when a class defined `__eq__`. It is the tuple of A1.3
with names in place of positions.

### Ordering

`@dataclass(order=True)` adds `<`, `>` and the rest by comparing the fields **as a tuple, in the order they
are declared**. Declare `obs_date` before `ticker` and `sorted(observations)` orders by date, then by
ticker, then by every later field. Dates written as `"2026-03-14"` sort correctly as text, which is one
reason that format is the standard.

## Which shape for which record

| Shape | Named fields | Can be changed | Use it for |
|---|---|---|---|
| `tuple` | no | no | a pair or triple used on the spot |
| `dict` | keys, unchecked | yes | lookups, and data whose keys vary |
| `@dataclass` | yes | yes | state that changes: a blotter, a price history |
| `@dataclass(frozen=True)` | yes | no | facts: a trade, a price, a target |

Two cautions a professional would add. Freezing is shallow: a frozen record that holds a list cannot be
given a different list, but the list itself can still be appended to, so give frozen records tuples. And a
dataclass checks its hints no more than a function does. `quantity: int` documents; only what you write in
`__post_init__` enforces. A tool that enforces every field automatically is the subject of the next lesson.
