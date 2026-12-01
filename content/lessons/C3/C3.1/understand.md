# Discounting and the dividend discount model

The Thackeray Trust holds Eastmere Water (EMW) for one reason: the dividend. Camille Laurent wants to tell the
trustees what that stream of dividends is worth today, and how much of the share price rests on an assumption
about growth. Answering her needs three ideas: the present value of a cash flow stream, the Gordon growth model,
and its multi-stage extension.

## Present value of a stream

Money later is worth less than money now, because money now can be invested (C1.4). At an annual rate $r$, a
cash flow $C_k$ received $k$ years from today is worth $C_k / (1 + r)^k$ today. A stream is the sum:

$$
PV = \sum_{k=1}^{n} \frac{C_k}{(1 + r)^k}
$$

where $C_k$ is the cash flow at the **end** of year $k$ and $r$ is the required return, a decimal. This is the
house convention for valuation: annual discounting, cash flows at year ends, the first one a full year away.

NumPy evaluates the whole sum in one line, with no loop (A3.2):

```python
import numpy as np

cash_flows = np.array([3.43, 3.53, 3.64])         # USD per share, years 1 to 3
years = np.arange(1, len(cash_flows) + 1)          # 1, 2, 3
pv = (cash_flows / (1 + 0.07) ** years).sum()      # 9.26
```

The position of a cash flow in the array **is** its year. Shift the years by one and every value changes.

## A share is a stream that never ends

A shareholder who never sells receives dividends for as long as the company exists. If the last dividend paid
was $D_0$ and dividends grow at a constant rate $g$ a year, next year's is $D_1 = D_0(1 + g)$ and the stream is a
geometric series. Its sum, when $g < r$, is the **Gordon growth model**:

$$
P_0 = \sum_{k=1}^{\infty} \frac{D_0 (1+g)^k}{(1 + r)^k} = \frac{D_1}{r - g}
$$

| Symbol | Meaning |
|---|---|
| $P_0$ | value per share today |
| $D_0$ | the dividend most recently paid |
| $D_1$ | next year's dividend, $D_0(1+g)$ |
| $r$ | required return on the share, a decimal |
| $g$ | growth of the dividend, every year, for ever |

Two rules follow from the derivation, and both are frequent sources of error:

1. **The numerator is next year's dividend.** Dividing $D_0$ by $r - g$ undervalues the share by a factor of
   $1 + g$.
2. **$g$ must be below $r$.** The series only converges when each term is smaller than the last. At $g = r$ the
   formula divides by zero; above it, it returns a negative price. Neither is a valuation: it means the
   assumptions describe a stream worth more than any finite amount.

For Eastmere Water: the FY2025 dividend was USD 3.3283, paid in April 2026. Take Tobias's required return of
7 per cent (lesson C3.2 shows where such a number comes from):

```python
last_dividend = 3.3283
for growth in (0.02, 0.03, 0.04):
    print(growth, round(last_dividend * (1 + growth) / (0.07 - growth), 2))
# 0.02 67.9    0.03 85.7    0.04 115.38
```

One percentage point of growth moves the value by a quarter to a third, because it moves the denominator
$r - g$ from 5 points to 4, or from 4 to 3. This is Camille's answer in miniature: the closer $g$ comes to $r$,
the more of the price is a bet on growth.

A strict reader would add one thing. The FY2026 dividend will be paid in April 2027, about six months after
the share price of 30 October 2026 used here, not a full year. The house convention treats it as a year away;
the error is small next to the uncertainty in $g$.

## Reading the formula backwards

The price is observed; growth is not. Rearranging $P_0 = D_0(1+g)/(r-g)$ gives the perpetual growth a price
implies:

$$
g = \frac{P_0 \, r - D_0}{P_0 + D_0}
$$

At 65.26, Eastmere's price implies dividend growth of about 1.8 per cent a year for ever, at a 7 per cent
required return. A related figure: a dividend that never grew would be worth $D_0 / r$, so the share of the
price that pays for growth is $1 - (D_0 / r) / P_0$.

## When growth cannot be constant: multi-stage models

Highveld Utilities (HVU) has raised its dividend by 12 per cent a year. That cannot continue for ever at a
required return near 12 per cent. A **multi-stage** model lets growth follow an explicit path for $N$ years and
then settle at a long-run rate $g_\infty$:

$$
P_0 = \sum_{k=1}^{N} \frac{D_k}{(1 + r)^k} + \frac{1}{(1 + r)^N} \cdot \frac{D_{N+1}}{r - g_\infty}
$$

where $D_k = D_{k-1}(1 + g_k)$ along the path and $D_{N+1} = D_N(1 + g_\infty)$. The second term is a Gordon value
standing at the end of year $N$, so it is discounted by $N$ years, not $N + 1$. During the explicit years growth
may exceed $r$; only $g_\infty$ must stay below it.

| Stage | What it represents | What constrains it |
|---|---|---|
| explicit years | the company's own near-term prospects | evidence: history, payout, earnings |
| terminal growth $g_\infty$ | a mature company for ever | the long-run growth of the economy |

The terminal term is usually most of the value. For Highveld, with growth fading from 12 to 6 per cent over five
years and 5 per cent thereafter, about three quarters of the value sits in the years after year five.

## The caveat a professional adds

A dividend discount model values the dividends a company chooses to pay, not the business that earns them. A
company can pay a dividend it has not earned by borrowing (C2.5 called this a dividend that is not covered), and
the model will reward it. And every output is conditional on two numbers that nobody observes: $r$ and $g$. A
value to the cent is arithmetic; whether it is right depends entirely on those inputs.
