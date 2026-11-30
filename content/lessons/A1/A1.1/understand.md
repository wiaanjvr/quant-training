# Numbers, variables and returns

Dev's spreadsheet has two faults, and both are older than spreadsheets. One is about **how computers store
numbers**. The other is about **what a return is and which units it is in**. Fix your understanding of both
and most of the errors that reach client reports never get written.

## Names point at values

```python
start_price = 84.20
end_price = 91.75
shares = 1_500
```

`=` is not "equals". It means *store the value on the right under the name on the left*. Python runs top to
bottom, so a name exists only after its line has run. Choose names that state what the value **is**
(`start_price`, not `p1`): the next reader of this code is a colleague who has to trust it with client money.

## Two kinds of number

| Type | Example | Used for |
|---|---|---|
| `int` | `1_500` | counts: shares, days, clients. Exact, however large. |
| `float` | `84.20` | measurements: prices, rates, returns. Approximate. |

```python
7 / 2     # 3.5   true division: always a float
7 // 2    # 3     floor division: the whole part
7 % 2     # 1     the remainder
1.08 ** 10  # 2.1589...  power: ten years at 8%
```

## Floats are approximations

A float is stored in binary. Just as $\tfrac{1}{3}$ cannot be written exactly in decimal, $0.1$ cannot be
written exactly in binary, so Python keeps the nearest value it can represent:

```python
0.1 + 0.2          # 0.30000000000000004
0.1 + 0.2 == 0.3   # False
```

That error is about one part in $10^{16}$. It will never matter to a valuation. It matters enormously to an
`==`. Three working rules:

1. **Never compare floats with `==`.** Ask whether they are close enough: `abs(a - b) < tolerance`.
2. **Round for display, not for storage.** `round(value, 2)` is for the report. Rounding in the middle of a
   calculation throws away information you cannot get back.
3. **Know your tolerance.** For money it is usually half of the smallest unit: two amounts agree "to the
   cent" when they differ by less than 0.005.

This is where Dev's missing cent comes from: thousands of position values, each rounded a little too early.

## Functions, in one minute

Every calculation you write for the firm is packaged as a **function**, so that it has one definition and
everyone calls the same one.

```python
def growth_factor(start_value, end_value):
    """Return end value as a multiple of start value."""
    return end_value / start_value

factor = growth_factor(200.0, 250.0)   # 1.25
```

`def` names the function and its **parameters**. The indented lines are its body. `return` hands a value back
to whoever called it. A function that only `print`s shows a number to a person and returns `None` to the
code, so nothing else can use the result. Lesson A1.5 goes much deeper; for now you need exactly this much.

## What a return is

The **simple return** over a period is the change in value relative to where you started:

$$R = \frac{P_1 - P_0}{P_0} = \frac{P_1}{P_0} - 1$$

where $P_0$ is the starting value and $P_1$ the ending value. If the holding paid income $D$ during the period
(dividends, coupons), the **total return** counts it:

$$R_{\text{total}} = \frac{P_1 + D - P_0}{P_0}$$

Ignoring $D$ understates what the client actually earned. For a high-dividend share held for a decade it
understates it badly.

### One convention for units

The same return can be written three ways, and mixing them is how a "10" ends up where a "0.10" belongs:

| Form | Value | Where it is used |
|---|---|---|
| decimal | `0.0125` | **all calculations at this firm** |
| percentage | `1.25%` | client-facing reports |
| basis points | `125 bp` | fees, yields, spreads (1 bp = 0.0001) |

Calculate in decimals. Convert only at the moment something is shown to a person.

### Returns compound; they do not add

To combine consecutive periods, multiply growth factors:

$$1 + R_{\text{total}} = (1 + R_1)(1 + R_2)\cdots(1 + R_n)$$

A fund that gains 50% and then loses 50% has not broken even: $1.5 \times 0.5 = 0.75$, a loss of 25%. The same
logic run forwards gives the **future value** of money growing at a constant annual rate $r$ for $n$ years,

$$FV = PV\,(1 + r)^n$$

and run backwards it gives the constant annual rate that turns $PV$ into $FV$, the **compound annual growth
rate**:

$$\text{CAGR} = \left(\frac{FV}{PV}\right)^{1/n} - 1$$

CAGR describes a smooth path between two points. It says nothing about how rough the real journey was, and
nothing at all about next year. You will meet that caveat again in every track of this curriculum.
