# Functions: reusable analytics

The committee pack ranks the firm's holdings by weight, by return and by valuation. It does so with eleven
scripts, each a copy of the last with three lines edited, and two of them disagree about what "top five"
means. Copies drift. The cure is not more careful copying. It is to write each idea **once**, as a function
small enough to trust, and to combine functions instead of editing them.

## A function is a contract

```python
def position_value(shares, price):
    """Return the market value of a position, in the currency of `price`."""
    return shares * price
```

The `def` line states what the function needs. The `return` states what it gives back. The **docstring**, the
string on the first line of the body, states what that value means, and above all its units. A reader who
sees `0.31` cannot tell a decimal weight from a percentage; a docstring that says "weight as a decimal"
settles it before anyone has to ask.

Arguments can be passed by position or by name, and parameters can have **defaults**:

```python
def management_fee(value, rate=0.01, minimum=500.0):
    """Return the annual fee in currency units: value * rate, but never less than `minimum`."""
    return max(value * rate, minimum)

management_fee(200_000)                    # 2000.0   both defaults used
management_fee(200_000, minimum=5_000.0)   # 5000.0   one default overridden, by name
```

A default should be the value most callers want. A keyword argument makes a call explain itself without
anyone opening the function.

### The mutable-default trap

A default value is created **once**, when the `def` line runs, not each time the function is called. If it is
a list or a dict, every call that relies on the default shares the same object:

```python
def add_ticker(ticker, watchlist=[]):      # one list, shared by every call
    watchlist.append(ticker)
    return watchlist

add_ticker("HLX")    # ['HLX']
add_ticker("ORB")    # ['HLX', 'ORB']   the first caller's ticker is still there
```

The safe pattern is `watchlist=None` in the signature and `if watchlist is None: watchlist = []` inside.

## Scope: what a function can see and touch

Names assigned inside a function are **local**: they exist only while it runs. A function can *read* a
variable defined outside it, but then its answer depends on something that does not appear in its
parameters, and nobody calling it can tell. Assigning to a name inside a function creates a new local
variable; it does not change the outer one.

The functions worth having are **pure**: the result depends only on the arguments, and nothing outside is
changed, the arguments included. `holdings.sort()` reorders the caller's list. `sorted(holdings)` returns a
new list and leaves the original alone. A pure function can be tested in one line, called from eleven
places, and audited a year later without wondering what else it touched.

## Functions are values

A function can be handed to another function, exactly as a number can. This is what lets one ranking answer
every question:

```python
def by_weight(holding):
    return holding["weight"]

sorted(holdings, key=by_weight)                 # smallest weight first
sorted(holdings, key=by_weight, reverse=True)   # largest first
max(holdings, key=by_weight)                    # the single largest position
```

`sorted` calls the **key function** once per item and orders the items by what it returns; `min` and `max`
accept a key in the same way. Python's sort is **stable**: items with equal keys keep their original order,
and that holds with `reverse=True` as well. Sorting ascending and then reversing the list flips the ties,
which is exactly how two scripts came to disagree about fifth place.

A `lambda` is a function written inline and limited to a single expression:

```python
sorted(holdings, key=lambda holding: holding["return_1y"], reverse=True)
```

Use one for a throwaway key. If the logic deserves a name, a docstring or a second line, write a `def`.

## Comprehensions

A comprehension builds a collection from a loop and an optional condition, in one expression:

| To build | Write |
|---|---|
| a list of every ticker | `[h["ticker"] for h in holdings]` |
| only the tickers above a 20% weight | `[h["ticker"] for h in holdings if h["weight"] > 0.2]` |
| a dict of ticker to weight | `{h["ticker"]: h["weight"] for h in holdings}` |
| the set of distinct sectors | `{h["sector"] for h in holdings}` |
| a total, without building a list | `sum(h["weight"] for h in holdings)` |

Each is the collect or running-total pattern from A1.4. The condition still has to say what happens to
missing data: `None > 15` is an error however short the syntax. And a comprehension that needs three
conditions and a nested loop is a `for` loop that wants to be written out.

## Composing small functions

```python
def net_return(gross_return, fee_rate=0.01):
    """Return the one-year return after fees, as a decimal."""
    return gross_return - fee_rate

def net_returns(holdings, fee_rate=0.01):
    """Return a dict of ticker -> one-year return after fees (decimals)."""
    return {h["ticker"]: net_return(h["return_1y"], fee_rate) for h in holdings}
```

`net_returns` contains no fee logic of its own. If the firm's fee calculation ever changes, it changes in
one place and every page of the pack follows. Formatting stays at the edge, where a number finally becomes
text: `f"{0.3104:.1%}"` gives `'31.0%'`, as in A1.2.

One caution that no amount of clean code removes. A function that ranks by one-year return makes that
ranking effortless to produce. It does not make one-year return a good reason to own anything. The tool
answers the question it is asked; choosing the question remains the committee's job.
