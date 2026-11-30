# Decisions and loops: screening rules

Three analysts read down the same spreadsheet with the same three rules and produce three different lists.
The rules are not the problem. People apply rules by eye, and eyes get tired around row 140. A rule written
as code is applied to row 2,000 exactly as it is to row 1, and writing it forces you to decide in advance
what happens when the data does not fit. That is where the expensive mistakes hide.

## Conditions: questions with a yes-or-no answer

A comparison evaluates to `True` or `False`, and comparisons chain as they do in mathematics:

```python
market_cap = 6_500                  # in millions
market_cap >= 10_000                # False
2_000 <= market_cap < 10_000        # True
```

Combine them with `and`, `or` and `not`. `if`, `elif` and `else` then choose which lines run. Python tests
the branches from the top and runs **the first one that is true**, so the order of the tests is part of the
rule:

```python
if market_cap >= 10_000:
    bucket = "large"
elif market_cap >= 2_000:           # only reached when the first test was false
    bucket = "mid"
else:
    bucket = "small"
```

Boundaries are where screens disagree. "At least 2,000" is `>=`. "More than 2,000" is `>`. They differ for
exactly one value, and it is always the value somebody asks about.

### Say what you mean

Python accepts any value as a condition. Zero, `0.0`, `""`, empty collections and `None` count as false;
everything else counts as true. That shortcut merges cases which are different:

```python
earnings = 0.0
if earnings:              # false for 0.0 and for None: break-even looks like "no data"
    print("has earnings")
if earnings is None:      # asks precisely: is the figure missing?
    print("missing")
if earnings > 0:          # asks precisely: was there a profit?
    print("profitable")
```

### Meaningless data is a decision

Price-to-earnings is the share price divided by earnings per share. When earnings are zero the ratio does
not exist. When they are negative it is a negative number that means nothing, and a "cheapest first" list
sorted on it puts a loss-making company at the top. The honest value is `None`: *not meaningful*. Returning
it is a decision you make on purpose, and every rule that later reads the ratio must then say what it does
with `None`. A figure that is absent from a record altogether can be read the same way:
`company.get("eps")` gives `None` where `company["eps"]` would raise a `KeyError`.

## Loops: the same rule for every row

`for` runs a block once per item.

| To visit | Write |
|---|---|
| each item of a list | `for price in prices:` |
| each key and value of a dict | `for ticker, value in holdings.items():` |
| the numbers 0 to 11 | `for month in range(12):` |
| position and item together | `for month, price in enumerate(prices, start=1):` |
| two lists side by side | `for ticker, price in zip(tickers, prices):` |

Inside a loop, `continue` skips to the next item and `break` leaves the loop entirely. Use `continue` to step
over a record you cannot use, and `break` when the answer is already known.

`while` repeats for as long as a condition holds. Reach for it only when the number of steps cannot be known
in advance:

```python
value = 1.0
years = 0
while value < 2.0:        # how long until money doubles at 8% a year?
    value = value * 1.08
    years += 1
print(years)              # 10
```

Something inside a `while` loop must move it towards its exit. With a growth rate of zero the condition
above would stay true for ever, so a case like that has to be dealt with *before* the loop starts.

## Accumulators: carrying an answer through a loop

Almost every loop keeps a running answer in a variable that is created before the loop and updated inside it.

| Pattern | Before the loop | Inside the loop |
|---|---|---|
| running total | `total = 0.0` | `total += value` |
| count | `count = 0` | `if rule_holds: count += 1` |
| running maximum | `peak = prices[0]` | `if price > peak: peak = price` |
| collect | `passed = []` | `if rule_holds: passed.append(ticker)` |
| best so far | `best = None` | `if best is None or value > best: best = value` |

In A1.3 you computed the weight of one position. With a loop you can compute all of them: one pass for the
total, a second to divide each value by it.

```python
total = 0.0
for value in holdings.values():
    total += value

weights = {}
for ticker, value in holdings.items():
    weights[ticker] = value / total
```

## Drawdown: how far below the peak

A client does not experience volatility. A client experiences opening a statement and seeing less than they
once had. The **drawdown** at time $t$ measures exactly that, the fall from the highest value reached so far:

$$D_t = \frac{P_t}{\max(P_0, \dots, P_t)} - 1$$

where $P_t$ is the price at time $t$ and the maximum is taken over every price up to and including it. $D_t$
is zero at a new high and negative otherwise. It is a simple return, measured from the peak instead of from
the start. The **maximum drawdown** is the worst value in that series:

$$\text{MDD} = \min_t D_t$$

It is a negative decimal: `-0.1875` is a fall of 18.75% from a peak to the trough that followed. In code it is
two accumulators in one loop, a running maximum and a worst-so-far:

```python
peak = prices[0]
worst = 0.0
for price in prices:
    if price > peak:
        peak = price
    drawdown = price / peak - 1
    if drawdown < worst:
        worst = drawdown
```

Maximum drawdown is **path dependent**. Two holdings can begin and end a year at the same prices, with the
same return, while one of them was down 30% in between. The order of the prices matters, so the measure
cannot be computed from the first and last values alone.

It is also a description of one history. The worst fall so far tells you how bad it has been, not how bad it
can get: every record low was, the day before, deeper than anything on the chart.
