# Collections: the holdings book

Naledi asked a simple question: which clients hold Helix, and what share of each portfolio is it? It took
Dev two hours, because the firm's holdings live in forty-one spreadsheet tabs and a spreadsheet cannot be
asked a question. Python has four built-in containers. Each answers a different kind of question, and
choosing the right one is most of the work.

| Container | Written as | Keeps order | Can change | Use it for |
|---|---|---|---|---|
| `list` | `[84.2, 12.5]` | yes | yes | many of the same thing: values to rank, prices through time |
| `tuple` | `("HLX", 1500, 65.0, 84.5)` | yes | no | one fixed record |
| `dict` | `{"HLX": 420_000}` | as inserted | yes | looking something up by name |
| `set` | `{"HLX", "ORB"}` | no | yes | membership and overlap, with no repeats |

## Lists: ordered and changeable

```python
values = [420_000, 310_000, 150_000]
values[0]                          # 420000   indexing and slicing work as they do for strings
values.append(90_000)              # the list itself grows
len(values), sum(values), max(values)   # (4, 970000, 420000)
sorted(values, reverse=True)[:2]   # [420000, 310000]   the two largest, as a new list
```

`sorted(values)` returns a **new** list. `values.sort()` reorders the list in place and returns `None`, so
`ordered = values.sort()` leaves `ordered` holding nothing. It is the most common list mistake.

## Tuples: one fixed record

```python
position = ("HLX", 1_500, 65.0, 84.5)             # ticker, shares, cost price, current price
ticker, shares, cost_price, price = position      # unpacking: one name per item, in order
position[0]                                       # 'HLX'   indexing works too
```

A tuple cannot be changed once made, and that is the point: the record of a position should not quietly
gain or lose a field. Use a tuple when the items are different things in a fixed order, and a list when they
are many of the same thing.

## Dictionaries: look up by name

```python
holdings = {"HLX": 420_000, "ORB": 310_000, "VEX": 150_000}
holdings["ORB"]              # 310000
holdings["KST"]              # KeyError: not held
"KST" in holdings            # False
holdings.get("KST", 0)       # 0       a default instead of an error
holdings["KST"] = 90_000     # adds the key, or replaces its value if it exists
holdings.pop("KST")          # removes the key and hands back its value
sum(holdings.values())       # 880000
max(holdings, key=holdings.get)                    # 'HLX'
sorted(holdings, key=holdings.get, reverse=True)   # ['HLX', 'ORB', 'VEX']
```

Treating a dictionary as a sequence gives you its **keys**. The `key=` argument tells `max` and `sorted`
what to compare *by*: here, each ticker's market value instead of its spelling. A dictionary remembers the
order in which its keys were added, which has nothing to do with the size of their values.

## Sets: membership and overlap

```python
sectors = ["Industrials", "Energy", "Industrials"]
set(sectors)        # {'Energy', 'Industrials'}   repeats collapse

vale = {"HLX", "ORB", "VEX"}
okafor = {"ORB", "KST"}
vale & okafor       # {'ORB'}                        held by both
vale | okafor       # {'HLX', 'KST', 'ORB', 'VEX'}   held by either
vale - okafor       # {'HLX', 'VEX'}                 held by Vale only
```

A set has no order and prints in whatever order it likes. When a result is headed for a report,
`sorted(a_set)` turns it into a list with an order you can rely on. `set(holdings)` is the set of a
dictionary's keys, and `len()` of a set counts distinct items.

## Two names, one object

```python
book = {"HLX": 420_000}
what_if = book          # not a copy: a second name for the same dictionary
what_if["HLX"] = 0
book["HLX"]             # 0   the book of record has been changed
```

Lists, dictionaries and sets are **mutable**, and assignment never copies. `dict(book)`, `list(values)` and
`set(names)` make independent copies. A function that receives a collection is holding the caller's own
object, so a function that sorts, pops or assigns into its argument is changing somebody else's data.
Unless changing it is the stated purpose, build something new and return that.

## Portfolio weights

The **weight** of a position is its share of the portfolio's value:

$$w_i = \frac{V_i}{\sum_j V_j}$$

where $V_i$ is the market value of position $i$ and the sum runs over every position in the portfolio.
Weights are decimals and always sum to one. They are how a portfolio is really described: "Helix is 42% of
the book" tells a portfolio manager something that "Helix is worth 420,000" does not.

**Concentration** is how much of the portfolio rides on its largest positions: the largest single weight,
or the combined weight of the top three. Client mandates often put a ceiling on it.

Two cautions a professional would add. Weights are relative, so every purchase, sale and price move changes
all of them: a position can pass a limit without anyone trading. And a low top-three weight shows that the
money is spread across *names*, not that the names behave differently from one another. Five energy
companies are one bet. Measuring that properly needs covariance, which arrives with portfolio theory in
module C4.
