# Exceptions and validation

Monday's screen returned twenty companies from a universe of sixty and reported no error. A fortnight
earlier a suspended share had arrived in the vendor feed with a price of zero; the weekly price update
divided by it and stopped at row twenty-one. An analyst made the crash go away by wrapping the loop in code
that swallows every error. Since then the first bad row has ended the run quietly and taken every row behind
it. Two separate things went wrong: a calculation accepted an input it should have refused, and an error
was hidden instead of handled.

## An exception is a refusal

When Python cannot carry out an operation it **raises an exception**: it abandons what it was doing and says
why.

```python
0.49 / 0.0                 # ZeroDivisionError: float division by zero
float("n/a")               # ValueError: could not convert string to float: 'n/a'
{"eps": "0.49"}["price"]   # KeyError: 'price'
```

The exception travels outwards, from the function where it was raised to the code that called it, and on
up. If nothing catches it the program stops and prints a traceback. Read a traceback from the bottom: the
last line gives the type and the message, and the lines above it say where.

## Catching: `try` and `except`

```python
try:
    price = float(text)
except ValueError as error:     # this type only; `error` is the exception itself
    print("rejected:", error)
else:
    print("parsed:", price)     # runs only when the try block raised nothing
finally:
    print("done")               # runs whatever happened
```

Name the type you are prepared to handle. Several types can share a handler:
`except (ValueError, KeyError) as error:`. Anything you did not name keeps travelling outwards, and that is
the behaviour you want, because it is a problem you did not foresee.

A bare `except:` catches everything, your own mistakes included:

```python
try:
    earnings_yield = eps / pirce    # a typo: NameError, on every row
except:
    pass                            # swallowed, every time
```

This runs without complaint and computes nothing. A handler that names nothing and records nothing turns
bugs into missing data.

### Where the `try` sits decides what a failure costs

```python
try:                                  # one failure ends the run
    for row in feed:
        screen(row)
except ValueError:
    pass
```

```python
for row in feed:                      # one failure costs one row
    try:
        screen(row)
    except ValueError as error:
        rejected.append((row["ticker"], str(error)))
```

The first shape is how forty companies disappeared. The second loses only the bad row and keeps the
evidence: `str(error)` is the exception's message as text.

## Raising: your rules, enforced

Python objects only to what it cannot compute. It divides by a *negative* price without hesitation:

```python
(110.0 - -100.0) / -100.0    # -2.1, and no error at all
```

Whether a value makes sense is your rule, and `raise` is how you enforce it:

```python
def simple_return(start_price, end_price):
    """Simple return as a decimal. Raises ValueError if start_price is not positive."""
    if start_price <= 0:
        raise ValueError(f"start price must be positive, got {start_price}")
    return (end_price - start_price) / start_price
```

Tests like this at the top of a function, before any work is done, are **guard clauses**. `ValueError` is
the conventional type for a value of the right kind that is not acceptable. The message is written for
whoever has to repair the data: name the input, state the rule, show what arrived.

A handler can also replace a vague error with a useful one:

```python
try:
    price = float(text)
except ValueError as error:
    raise ValueError(f"price is not a number: '{text}'") from error
```

`from error` keeps the original attached as the cause, so the traceback shows both. A plain `raise` inside
a handler re-raises the exception it caught, unchanged, for when you want to note a failure and still let
it stop the program.

## `None`, or an exception?

Earlier lessons returned `None` for a P/E that does not exist. That was right, and it is a different
situation:

| | Return `None` | Raise |
|---|---|---|
| What happened | a normal fact: a loss-making company has no meaningful P/E | the input is wrong: a zero price, text where a number belongs |
| The caller | must decide what absence means, every time | cannot carry on by accident |
| If the caller forgets | `None` flows on and fails somewhere else, later | the program stops at the cause, with the reason |

`None` says *there is no answer*. An exception says *I was not given what I need to produce one*. Filing
bad data under `None` hides it inside a legitimate category.

## Validate at the boundary, then skip and record, or stop

Data is least trustworthy at the point where it enters: a vendor feed, a file, something typed by hand.
Validate it there, once, and the code further in can rely on it. When something fails, there are two honest
responses:

- **Skip and record.** The fault lies in one record. Reject it with its reason and carry on. Every record
  ends in one of two lists, so that accepted plus rejected equals received.
- **Stop.** The fault lies in the batch: a column is missing, the account itself is wrong. Every record
  would fail, or worse, pass wrongly. Raise, and let nobody use a partial result.

The third response, skipping without recording, is how a list of sixty becomes a list of twenty.

One caution a professional would add. Validation catches the impossible, not the incorrect. A price of
66.43 that should have been 64.63 passes every rule you can write. An empty reject list means the data
could be true. It does not mean that it is.
