# Classes: modelling a security and a position

Dev's holdings book is a dictionary of dictionaries:

```python
book = {"ORB": {"qty": 4_000, "price": 31.50, "ccy": "USD"}}
book["ORB"]["price"] = -31.50     # accepted
book["ORB"]["prcie"] = 31.50      # accepted too: a new key, and the bad price is still there
```

A dictionary holds whatever it is handed. Nothing in it knows that a price cannot be negative, so every
script that reads the book has to remember to check, and one always forgets. A **class** puts the data and
its rules in the same place.

## A class is a blueprint; an instance is one object

```python
class Position:
    """A holding of one security."""

    def __init__(self, ticker, quantity, price):
        self.ticker = ticker
        self.quantity = quantity      # units held
        self.price = price            # per unit, in the security's currency

    def market_value(self):
        """Return quantity times price, in the security's currency."""
        return self.quantity * self.price

orbis = Position("ORB", 4_000, 31.50)   # Python creates the object, then runs __init__ on it
orbis.quantity                           # 4000       an attribute
orbis.market_value()                     # 126000.0   a method
```

`Position` is the class and `orbis` is an **instance** of it, with its own **attributes**. A **method** is a
function defined inside the class. Its first parameter, `self`, is the instance it was called on:
`orbis.market_value()` means `Position.market_value(orbis)`. `__init__` is the method Python runs on every
new instance to set it up. Each instance carries its own state, and `market_value()` reads that state at
the moment it is called, so it cannot go stale the way a stored total does.

## Invariants: rules the object keeps

An **invariant** is a condition that holds for every object of the class, always. Enforce it where the
object is made, with the `raise` you met in A1.6:

```python
    def __init__(self, ticker, quantity, price):
        if price < 0:
            raise ValueError(f"price cannot be negative: {price}")
        ...
```

`Position("ORB", 4_000, -31.50)` now fails at the door, and no report downstream needs a check of its own.

## Properties: rules that survive assignment

`__init__` runs once. `orbis.price = -31.50` the following evening walks straight past it. A **property**
runs a method whenever an attribute is read or assigned:

```python
class Position:
    def __init__(self, ticker, quantity, price):
        self.ticker = ticker
        self.quantity = quantity
        self.price = price               # goes through the setter below

    @property
    def price(self):
        """Price per unit, in the security's currency."""
        return self._price

    @price.setter
    def price(self, value):
        if value < 0:
            raise ValueError(f"price cannot be negative: {value}")
        self._price = value

    @property
    def market_value(self):              # computed on every read; no setter, so read-only
        return self.quantity * self._price
```

The value lives in `_price`. The leading underscore is a convention that says "internal: use `price`".
Callers still write `orbis.price` and `orbis.price = 33.10`, but each assignment now runs the rule, and a
refused assignment leaves the old price where it was. A property with no setter cannot be assigned at all
(`AttributeError`), which is how a figure is made read-only.

## Class attributes and the shared-list trap

A name assigned in the class body, outside any method, is a **class attribute**: one value shared by every
instance. That suits a constant and ruins anything an instance changes:

```python
class Position:
    CURRENCIES = ("USD", "GBP", "EUR", "ZAR")   # a constant: rightly shared
    trades = []                                  # one list for every position: a bug

    def record(self, quantity):
        self.trades.append(quantity)             # changes the shared list
```

Record a trade on Helix and it appears on Orbis. This is the mutable-default trap of A1.5 in a new place.
State that belongs to one object is created in `__init__`: `self.trades = []`.

## Special methods: how your objects behave with Python itself

Python calls methods with double-underscore names on your behalf.

| You write | Python calls | Without it |
|---|---|---|
| `repr(p)`, `print([p])`, the Variables panel | `p.__repr__()` | `<__main__.Position object at 0x10f3...>` |
| `p == q`, `p in positions` | `p.__eq__(q)` | `True` only when `p` and `q` are the same object |
| `p < q`, `sorted(positions)`, `min`, `max` | `p.__lt__(q)` | `TypeError` |

```python
    def __repr__(self):
        return f"Position({self.ticker!r}, {self.quantity!r}, {self.price!r})"

    def __eq__(self, other):
        if not isinstance(other, Position):
            return NotImplemented         # not mine to judge; Python then answers False
        return (self.ticker, self.quantity, self.price) == (other.ticker, other.quantity, other.price)

    def __lt__(self, other):
        return self.market_value < other.market_value
```

`!r` in an f-string inserts the `repr` of a value, so strings keep their quotes and the result reads like
the call that would rebuild the object: `Position('ORB', 4000, 31.5)`. `isinstance(other, Position)` asks
whether `other` is a `Position` before any of its attributes are touched.

Three cautions. Equality is a business decision: you choose the fields that make two records the same
thing, and the test should be exact. "Close enough" belongs in a method with a name, as in A1.1. Define
`__lt__` only when the class has one obvious order. This firm ranks positions by market value, so
`Position` qualifies; where the order depends on the question, `sorted(positions, key=...)` from A1.5 is
still the better tool. And once a class defines `__eq__`, its instances can no longer be dictionary keys or
members of a set, a restriction the frozen records of A2.3 lift.

## What a class cannot do

A `Position` that refuses a negative price guarantees that the book is *possible*. It does not make the
book *right*: 315.00 where 31.50 was meant is a perfectly valid price. Validation removes the impossible.
Finding the wrong still takes a reconciliation against a second source, and a person who asks why a
holding moved tenfold overnight.
