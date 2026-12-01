# Testing and debugging data code

Last quarter's pack said Northgate Brewing returned -46.5% in the second quarter. Northgate split 2-for-1 in
May: each share became two, the price halved, and nobody lost a penny. The true figure was +7.0%. The code
ran without an error and produced a number with four decimal places. Nothing in it could have told anyone
that the number was wrong. Tobias's answer is a rule: no figure leaves Research without a test that would
fail if it were wrong.

## A unit test is a function that asserts

A **unit test** calls one small function on a case you chose and states what must come back.

```python
def test_daily_returns_by_hand():
    # arrange: a table small enough to check with a pencil
    days = pd.to_datetime(["2026-05-13", "2026-05-14", "2026-05-15"])
    closes = pd.DataFrame({"NGB": [100.0, 110.0, 99.0]}, index=days)
    expected = pd.DataFrame({"NGB": [np.nan, 0.10, -0.10]}, index=days)
    # act
    result = daily_returns(closes)
    # assert
    pd.testing.assert_frame_equal(result, expected)
```

**Arrange, act, assert**: build the inputs, make one call, check one behaviour. `assert condition` does
nothing when the condition is true and raises `AssertionError` when it is false; the testing helpers below
raise the same error with a far better message. Name the test after the behaviour. A test is an ordinary
function: calling it either returns quietly or raises. Lesson A4.3 introduces pytest, which finds and runs
every `test_` function in a project.

## Fixtures you can check with a pencil

A **fixture** is the data a test runs on. For data code, build it by hand rather than loading the real feed:
three to six rows, with numbers whose answers are obvious (100 to 110 is +10%), and each one built to expose
one thing. A split on a known date. A gap of three days. Two shares, of which only one splits.

The expected value must come from somewhere other than the code: the definition, worked out by hand. A test
whose expected value was copied from the function's own output proves only that the code does what the code
does. Choose cases as a sceptic would: a typical case, the edge of a rule (the split date itself, the first
row, the longest gap that may be filled), and missing values.

## Comparing numbers, arrays and tables

`==` is the wrong tool twice over. `(104.0 + 3.0) / 100.0 - 1 == 0.07` is `False` because of float rounding,
and `np.nan == np.nan` is `False` by definition, so a correct table with a missing first row never equals
its expected value. The testing helpers compare within a tolerance and treat a missing value in the same
place as equal:

| Helper | Compares | Also checks |
|---|---|---|
| `np.testing.assert_allclose(actual, expected)` | arrays and lists, relative tolerance 1e-7 | shape |
| `pd.testing.assert_series_equal(left, right)` | values, relative tolerance 1e-5 for floats | index, name, dtype |
| `pd.testing.assert_frame_equal(left, right)` | every column | index, columns, their names, dtypes |

When a pandas helper fails it names the column, the share of values that differ, and both sides. It is also
strict about things you may not have thought of, and three messages are worth recognising:

- `Attribute "dtype" are different: int64 / float64`. The values may be equal, but one column holds whole
  numbers and the other floats, often because a missing value crept in. Pass `check_dtype=False` only if the
  type is not part of what you are testing.
- `Attribute "names" are different: ['ticker'] / [None]`. `pivot` names its axes after the columns they
  came from, `date` and `ticker`. Name your expected table's axes the same way, or pass `check_names=False`.
- `(None, <BusinessDay>)` or `(<QuarterEnd: startingMonth=12>, None)`. The dates are the same, but one index
  carries a frequency label (from `date_range` or `resample`) and the other does not. Pass
  `check_freq=False`, or build the expected table on the same index object as the input.

A refusal is tested by calling the function and failing the test if nothing is raised:

```python
def test_negative_ratio_is_refused():
    try:
        adjust_for_split(closes, "NGB", "2026-05-18", -2.0)
    except ValueError:
        return                                   # refused, as promised
    raise AssertionError("a negative ratio was accepted")
```

## A test earns its place by the faults it would catch

Ask of every test: if the code were wrong, would this fail? Imagine the broken versions one at a time. The
split is ignored. Returns are measured against the next day's close instead of the previous day's. The
split date itself is adjusted. A test asserting only that returns lie between -1 and 1 passes all three;
a hand-made table with a split on its third row, compared with `assert_frame_equal`, fails all three. The
workstation judges your tests that way: against the correct code, where they must pass, and against broken
versions, where at least one must fail.

## Debugging by method

When a number is wrong or a run dies, work by method:

1. **Read the traceback from the bottom.** The last line is the exception and its message
   (`KeyError: 'date'`: something asked a table for a column called `date`). Above it, find the last line that
   is in *your* code, not in pandas: that is where the request was made.
2. **Reproduce it on a minimal case.** Shrink the input until the fault still shows: four rows of one share
   instead of a year of twelve. Small cases run instantly and their right answers are obvious.
3. **Bisect the pipeline.** Check the output of each step in turn, its `.shape`, `.index`, `.dtypes` and a
   few values, until you find the first step whose output is wrong. The fault is in that step.
4. **Pin it with a test, then fix it.** Write the test that fails now, fix the code, watch it pass. It stays
   in the suite as a **regression test**, so the fault can never return unnoticed.

Two more habits. A fault that appears only the second time you run something is usually **state**: a
function that modified the table it was given. Run it twice on the same object and compare. And an
`assert` inside a pipeline, such as `assert closes.index.is_monotonic_increasing`, is a tripwire that stops
the run at the first broken assumption instead of three steps later. On your own machine, `breakpoint()`
pauses a program so that you can inspect its variables; the workstation has no console, so `print` and
`assert` do that job here.

A professional would add this. A passing suite shows that the cases you wrote give the answers you worked
out. It cannot show anything about the cases nobody wrote. Its value lies entirely in which faults it would
catch, and that is a question about the tests, not about the code.
