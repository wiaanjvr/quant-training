# Pydantic: validating data at the boundary

The custodian's new feed delivered a quantity of minus four thousand, a currency of `"zar "` and dates in
two formats. The frozen records of A2.3 would have stored all of it: every value a CSV reader produces is
text, and a hint such as `quantity: int` is a promise that nothing checks. **Pydantic** turns the same
annotations into rules that are applied whenever an object is built. A dataclass documents. A Pydantic
model enforces.

## A model is a set of rules

```python
from datetime import date
from pydantic import BaseModel, Field, ValidationError

class Position(BaseModel):
    ticker: str
    quantity: int = Field(gt=0)        # greater than zero
    price: float = Field(gt=0)
    as_of: date
    currency: str = "USD"

row = {"ticker": "HLX", "quantity": "250", "price": "41.50", "as_of": "2026-03-13"}
position = Position.model_validate(row)   # or Position(ticker="HLX", quantity=250, ...)
position.quantity    # 250                          an int
position.as_of       # datetime.date(2026, 3, 13)   a date
```

Each value was **checked** against its hint and, where the conversion was safe, **coerced**: `"250"` became
`250`, and the text `"2026-03-13"` became a `date`, a standard-library type that compares with `<`. Then the
constraints in `Field` were applied: `gt`, `ge`, `lt` and `le` for numbers, `min_length` and `max_length`
for text. `Literal["BUY", "SELL"]` and `float | None` mean what they meant in A2.3, except that now they
are enforced. Fields are always passed by name.

## Reading a ValidationError

```python
try:
    Position.model_validate({"ticker": "HLX", "quantity": -40, "price": "n/a"})
except ValidationError as error:
    for fault in error.errors():
        print(fault["loc"], fault["msg"])
# ('quantity',) Input should be greater than 0
# ('price',) Input should be a valid number, unable to parse string as a number
# ('as_of',) Field required
```

Pydantic checks **every** field before it raises, so one error carries all the faults. Each entry is a
dict: `loc` is a tuple that locates the fault (the field name comes first), `msg` says what is wrong, and
`input` is the offending value. `ValidationError` is a kind of `ValueError`, so the habits of A1.6 apply.

## Lax and strict

By default Pydantic is **lax**: it converts when nothing is lost.

| Input for `quantity: int` | Lax | Strict |
|---|---|---|
| `250` | 250 | 250 |
| `"250"` or `250.0` | 250 | refused |
| `250.5` or `"250 shares"` | refused | refused |

Lax suits a CSV, where everything is text. Strict suits data that should already be typed, such as JSON
from another system: `Field(strict=True)` on one field, or `model_validate(data, strict=True)` for all of
them. Lax has a blind spot: a float field accepts the text `"25.000"` as twenty-five, and in much of Europe
that text means twenty-five thousand.

## Your own rules

```python
from typing import Literal, Self
from pydantic import field_validator, model_validator

class Confirmation(BaseModel):
    currency: Literal["USD", "GBP", "EUR", "ZAR"]
    trade_date: date
    settle_date: date

    @field_validator("currency", mode="before")
    @classmethod
    def tidy_currency(cls, value):          # raw input: it could be anything
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @model_validator(mode="after")
    def settles_after_trading(self) -> Self:
        if self.settle_date < self.trade_date:
            raise ValueError("settle_date is before trade_date")
        return self
```

A **field validator** receives one field's value and returns the value to keep. With `mode="before"` it
sees the raw input, ahead of the type check and the `Field` constraints. That is the place to normalise,
and the reason `"zar "` can still satisfy the `Literal`. Raw input can be any type, so touch it only if it
is what you expect, and hand everything else back for the type check to refuse. The default,
`mode="after"`, receives the converted value: the place for a rule about a value that is already the right
type. `@classmethod` sits beneath the decorator because the validator runs before any object exists; its
first parameter is the class.

A **model validator** with `mode="after"` runs once every field has passed, and is the place for a rule
that involves more than one field. It returns `self` (`Self` is the hint for "an instance of this class").
Its error has an empty `loc`, because no single field is at fault. In either kind, raise `ValueError` and
Pydantic turns it into a `ValidationError`.

## In and out

| Call | Does |
|---|---|
| `Model.model_validate(a_dict)` | validates a dict |
| `Model.model_validate_json(text)` | parses JSON text and validates it in one step |
| `model.model_dump()` | back to a dict of Python values |
| `model.model_dump(mode="json")` | a dict that `json.dumps` accepts: dates become text |

`model_config = ConfigDict(frozen=True, extra="forbid")` in the class body makes instances immutable and
refuses fields the model does not declare. By default, unknown fields are silently ignored.

## Validate once, at the edge

A1.6 set the principle: validate where data enters, once. A model makes it enforceable. Every function
that receives a `Position` knows that its quantity is a positive integer and its date is a date. None of
them needs to check again, and none of them can forget to. So put the model at the edge: the file reader,
the feed handler. Rows that fail are reported with their reasons, never
dropped in silence. Inside the boundary, code is short because it can trust what it is given. Records that
your own code builds from data already checked need no second gate, and a dataclass remains the right tool
for them.

The caution: validation proves that data is well formed, not that it is true. A quantity of 2,500 where
250 was meant passes every rule above. Catching that takes a reconciliation against a second source, and
no model replaces it.
