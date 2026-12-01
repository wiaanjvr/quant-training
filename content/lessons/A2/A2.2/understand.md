# Inheritance and polymorphism: one interface, many instruments

Naledi's valuation begins `if kind == "equity": ... elif kind == "bond": ...`, and so do the exposure
report, the fee run and the client statement. A fifth kind of holding means four edits, and the one that is
forgotten does not fail: it falls through and values a fixed deposit at nothing. The cure is to stop asking
a holding what it is, and to ask it to value itself.

## Inheritance: a subclass is a kind of its parent

```python
class Instrument:
    def __init__(self, name, currency):
        self.name = name
        self.currency = currency

    def describe(self):
        return f"{self.name}: {self.market_value():,.2f} {self.currency}"

class Equity(Instrument):                      # an Equity is an Instrument
    def __init__(self, name, currency, quantity, price):
        super().__init__(name, currency)       # let the parent set up its part
        self.quantity = quantity
        self.price = price

    def market_value(self):
        return self.quantity * self.price
```

`Equity` **inherits** everything `Instrument` defines, so `Equity(...).describe()` works although `Equity`
never mentions it. `super()` reaches the parent's version of a method. A subclass that defines `__init__`
replaces the parent's, so it must call `super().__init__(...)` itself, or the parent's attributes and
checks never happen. A subclass can also **override** any method by defining it again, and can extend the
parent's answer instead of discarding it: `return super().market_value() * 0.85`.

Python's own errors are a family built this way. `class MissingRate(ValueError)` with nothing but a
docstring in its body is a new error that every existing `except ValueError` already catches, because a
`MissingRate` is a `ValueError`.

## Polymorphism: one call, many behaviours

| Instrument | Market value, in its own currency |
|---|---|
| Equity | quantity x price |
| Fund | units x net asset value (NAV) per unit |
| Cash | the balance |
| Bond | face value x clean price / 100, plus accrued interest |

A bond's **clean price** is quoted per 100 of face value and leaves out the interest earned since the last
coupon. The holder is owed that **accrued interest** as well:

$$\text{accrued} = F \times c \times \frac{d}{365}$$

where $F$ is the face value, $c$ the annual coupon rate as a decimal and $d$ the days since the last coupon.
This is the actual/365 convention; other markets count days differently. A face value of 200,000 at a
clean price of 98.50, with a 4% coupon and 73 days accrued, is worth $197{,}000 + 1{,}600 = 198{,}600$.

The code that uses instruments needs to know none of this:

```python
total = sum(holding.market_value() for holding in holdings)
```

Python finds `market_value` on each object's own class at the moment of the call. That is
**polymorphism**. A sixth instrument is a new class, and this line does not change. It works inside the
family too: `describe` is written once, in `Instrument`, and its `self.market_value()` runs whichever
version belongs to the object in hand.

## Abstract base classes: a promise that is enforced

Nothing so far stops someone creating a bare `Instrument`, or a subclass with no `market_value`. The `abc`
module turns the interface into a requirement:

```python
from abc import ABC, abstractmethod

class Instrument(ABC):
    @abstractmethod
    def market_value(self):
        """Return the value today, in the instrument's own currency."""
```

A class with an abstract method it has not overridden cannot be instantiated. `Instrument(...)`, or a
subclass that forgot `market_value`, raises `TypeError` the moment an object is created, not at month end
as a silent zero.

## Encapsulation: the parent guards its own state

The properties of A2.1 matter more in a family. If `Instrument` checks the currency and exposes it as a
read-only property, every subclass inherits the rule, provided it calls `super().__init__` and never
writes `self._currency` itself. The underscore is a convention, not a lock, so the discipline is yours.
Keep the public surface small (a few methods and properties) and you stay free to change the inside.

## Duck typing: the interface is what an object can do

`sum(holding.market_value() ...)` never checks ancestry. Any object with a `market_value()` method works,
related to `Instrument` or not: if it walks like a duck and quacks like a duck, Python treats it as one.
Camille's property valuations, which come from another system, can sit in the same list.

| | Abstract base class | Duck typing |
|---|---|---|
| A missing method is found | when the object is created | when the method is first called |
| Shared code such as `describe` | inherited | not available |
| Works with classes you do not control | no | yes |

`hasattr(holding, "market_value")` asks what an object can do. `isinstance(holding, Instrument)` asks what
it descends from.

## Composition: has-a, not is-a

Inheritance says **is-a**, and promises that the child can stand in wherever the parent is expected.
**Composition** says **has-a**: an object holds other objects and uses them.

```python
class Portfolio:
    def __init__(self, client):
        self.client = client
        self._holdings = []                # a portfolio HAS holdings

    def add(self, holding):
        self._holdings.append(holding)

    def market_value(self):
        return sum(holding.market_value() for holding in self._holdings)
```

`class Portfolio(list)` would be shorter, and wrong. It would inherit `insert`, `extend`, `sort`, `clear`
and item assignment, each a way round whatever rule `add` enforces. Inheritance is also the wrong tool:

- for sharing a few lines. A fund is valued like an equity, but a fund is not an equity, and code that
  treats equities specially would silently include it;
- for a difference that is only data. A sterling equity and a dollar equity are one class with a
  `currency`;
- for things that vary independently. Instrument type, currency hedging and tax wrapper are three axes,
  and a class for every combination is dozens of classes.

Keep the family shallow, under one abstract base, and compose the rest.

None of this makes a valuation right. A `Bond` class that forgets accrued interest is wrong
polymorphically: in every report, at once, with no branch to compare it against.
