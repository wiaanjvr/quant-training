# Unit testing with pytest

On Tuesday somebody tidied one line of the dividend adjustment. Every total return in the firm changed, the
code ran without an error, and the first person to notice was a client's accountant. Nobody was careless.
What was missing was a way for the code to prove, in seconds and on every change, that it still gives the
answers it gave yesterday. That is what a test suite is for.

## A test is a function that asserts

A **unit test** calls one small piece of code with inputs you chose and states what must come back.

```python
# test_returns.py
import pytest
from vh.returns import total_return

def test_dividends_are_counted():
    # arrange: a case worked out by hand
    start_price, end_price, dividends = 100.0, 104.0, 3.0
    # act
    result = total_return(start_price, end_price, dividends)
    # assert
    assert result == pytest.approx(0.07)
```

**Arrange, act, assert**: set up the inputs, make one call, check one behaviour. `assert` does nothing when
its condition is true and raises `AssertionError` when it is false. Name the test after the behaviour, so
that a failure reads as a sentence.

Typing `pytest` in a terminal **discovers** tests by name: files called `test_*.py` or `*_test.py`, and
inside them the functions whose names start with `test`. It runs each one, reports every failure with the values involved,
and finishes with an **exit code**: `0` when everything passed, `1` when a test failed, `5` when it found no
tests at all. The workstation has no terminal, so you run the same thing from Python:

```python
exit_code = pytest.main(["-q", "-p", "no:cacheprovider", "test_returns.py"])
```

## Choosing cases

One example proves little. Choose cases the way a sceptic would:

| Kind | Question | For `total_return` |
|---|---|---|
| typical | does it do its job? | a price change *and* a dividend, with an answer that is not a round number |
| boundary | what happens at the edge of a rule? | no dividend at all; a starting price of exactly zero |
| invalid | does it refuse nonsense? | a negative dividend |

The expected value must come from somewhere other than the code: a hand calculation, the client agreement,
the definition. A test whose expected value was copied from the function's own output proves only that the
code does what the code does.

## Floats and errors

`(104.0 + 3.0) / 100.0 - 1` is `0.07000000000000006`, so `== 0.07` fails on correct code. Compare within a
tolerance instead:

```python
assert result == pytest.approx(0.07)               # relative: one part in a million by default
assert fee == pytest.approx(27_500.0, abs=0.005)   # or absolute: half a cent
```

To test that bad input is refused, name the exception you expect:

```python
with pytest.raises(ValueError):
    total_return(0.0, 104.0, 3.0)
```

The test passes only if the block raises `ValueError`. If it raises nothing, or something else, the test
fails.

## One test, many cases

When cases differ only in their numbers, write the test once and **parametrise** it. `parametrize` is a
decorator: it attaches a table to the function, and pytest runs the function once per row, reporting each
row as a separate test.

```python
@pytest.mark.parametrize("assets, expected", [
    (999_999.99, 0.0100),
    (1_000_000.00, 0.0075),     # exactly on the boundary
    (5_000_000.00, 0.0050),
])
def test_fee_rate(assets, expected):
    assert fee_rate(assets) == pytest.approx(expected)
```

## Fixtures

A **fixture** is a function that builds something tests need. A test asks for it by naming it as a
parameter, and pytest calls the fixture afresh for every test that does:

```python
@pytest.fixture
def household():
    return {"trust": 3_000_000.0, "isa": 600_000.0}

def test_household_is_not_modified(household):
    before = dict(household)
    household_fee(household)
    assert household == before
```

Because each test receives its own copy, one test cannot spoil the data of the next. Tests that do not
depend on each other can be run alone, or in any order.

## A suite is only as good as the bugs it would catch

A suite that passes tells you that the cases you wrote give the answers you expected. The useful question is
the reverse: **if this code were wrong, would a test fail?** Tuesday's change removed dividends from the
calculation. A suite in which every case has a dividend of zero stays green. So does one that asserts only
`result > 0`.

Professionals test their tests by breaking the code on purpose, one small change at a time, and checking
that something goes red. The workstation assesses your tests the same way: against the correct code, where
they must all pass, and against faulty versions, where at least one must fail.

## What a professional would add

Passing tests show that known cases still work. They cannot show that no bug exists, because nobody can
list every case. A green suite is evidence, not proof, and its weight depends entirely on which cases are
in it.
