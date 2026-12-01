# Clean code: writing for the next reader

Tobias's review of the screener runs to two pages. Not one note says the code gives a wrong answer. Most of
them say the same thing in different words: *I cannot tell what this intends.* Code is read far more often
than it is written, and at this firm the reader is somebody deciding whether to trust a number with client
money. This lesson is about making intent visible, and about changing code that already works without
changing what it does.

## Names say what a thing is

```python
def chk(d, t=0.2):
    return d["w"] > t

def is_overweight(position: dict, limit: float = MAX_POSITION_WEIGHT) -> bool:
    """True if the position's weight (a decimal) is above the limit."""
    return position["weight"] > limit
```

A name should answer what the reader would otherwise have to trace the code to find out: what is this, and
in what units? Functions are verbs or questions (`quarterly_fee`, `is_overweight`). Values are nouns
(`weight`, `annual_rate`). If a name needs a comment to explain it, change the name.

## Numbers get names too

`0.2` in a condition says how much but not what. Written in three places, it will one day be changed in
two. A **named constant** gives the number a meaning, a unit and one place to live:

```python
MAX_POSITION_WEIGHT = 0.20   # single-position limit, as a decimal of portfolio value
```

Constants sit at module level, in capitals, above the functions that use them.

## One job per function

A function should do one thing, and its name should say all of it. If the honest name contains "and"
(`load_and_convert_and_flag`), it is three functions. Small functions can be read at a glance, tested alone
and reused.

When the same rule appears three times, every change must be made three times, and one will be missed.
That is **duplication**. Remove it by writing the rule once and passing in what differs, as an argument or
as a row in a table:

```python
SETTLEMENT_DAYS = {"equity": 2, "bond": 1, "fund": 3}   # business days after the trade date

def settlement_days(asset_class: str) -> int:
    return SETTLEMENT_DAYS[asset_class]
```

A fourth asset class is now one new line, not a fourth copy of a function.

## Guard clauses instead of nesting

```python
def dividend_due(position):
    if position["quantity"] > 0:
        if position["bought"] < position["ex_date"]:
            return position["quantity"] * position["dividend"]
        else:
            return 0.0
    else:
        return 0.0
```

Each level of indentation is something the reader must hold in mind. A **guard clause** deals with one
reason to stop and returns at once:

```python
def dividend_due(position: dict) -> float:
    """Dividend payable on a position, in the share's currency."""
    if position["quantity"] <= 0:
        return 0.0
    if position["bought"] >= position["ex_date"]:
        return 0.0                      # bought on or after the ex-dividend date: no entitlement
    return position["quantity"] * position["dividend"]
```

The special cases are dismissed at the top and the main line of the function is no longer indented. Look at
what happened to each condition: `>` became `<=`, and `<` became `>=`. Inverting a condition is exactly
where behaviour changes by accident.

## Comments say why

```python
days += 1   # add one to days
days += 1   # the custodian counts the trade date as day one
```

The first comment repeats the code. The second records a decision the code cannot express. A docstring
states what a function returns and in what units; a comment explains why a line is the way it is. Delete
the rest.

## Refactoring: change the shape, not the behaviour

**Refactoring** is changing the structure of code without changing what it does. The definition is strict:
same inputs, same outputs, same errors, including behaviour you believe is wrong. If you find a defect on
the way, write it down and fix it later, in a separate change that says so. Other people's numbers may
depend on what the code does today.

You cannot keep a promise you cannot check, so the safety net comes first:

```python
RECORDED = [(0.10, False), (0.20, False), (0.21, True)]    # what the code does today

def test_overweight_is_unchanged() -> None:
    """Weights below, exactly on and above the limit."""
    for weight, expected in RECORDED:
        assert is_overweight({"weight": weight}) == expected, f"behaviour changed at {weight}"
```

`assert` does nothing when its condition is true and raises an `AssertionError`, with your message, when it
is false. Cases recorded from the existing code before a change are **characterisation tests**. They do
not claim that the behaviour is right, only that it has not moved. Include a case exactly on every limit,
because that is where a restructured condition goes wrong first. Then work in small steps: one rename, one
extraction, one inverted condition, and a run of the net after each. When it fails, the cause is the last
thing you touched. Module A4.3 turns this habit into full test suites.

## Formatters and linters

Two kinds of tool read code without running it.

| Tool | Examples | What it does | What it cannot see |
|---|---|---|---|
| **Formatter** | Black, `ruff format` | rewrites layout: spacing, line length, quotes | anything about meaning |
| **Linter** | Ruff, Flake8, Pylint | reports patterns that are usually mistakes: an unused import, a name that hides a built-in, `== None`, a bare `except`, a missing docstring | a misleading name, a function with three jobs, a wrong number |

A formatter ends arguments about style by making no decisions. A linter clears away mechanical faults so
that a human reviewer can spend their attention on intent. On this workstation the linter is Tobias: every
submission is passed through a static review, and from this module on a challenge can refuse to pass while
review notes remain.

## What a professional would add

Clean does not mean short or clever. A one-line expression that takes a minute to decode is worse than five
plain lines. Two numbers that happen to be equal are not duplication unless they are the same piece of
knowledge: merge a fee rate with a risk limit and changing one silently moves the other. Do not build an
abstraction for a case that has occurred once. And none of this makes a calculation right. Clean code that
computes the wrong thing is merely easier to read while it does so, which is still an improvement: it is
how the wrong thing gets found.
