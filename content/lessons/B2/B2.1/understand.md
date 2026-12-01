# Functions and limits: value as a function of rates

The Ashworth family will put GBP 1,000,000 on deposit for ten years at 4% a year. One bank compounds monthly,
one daily, and a third advertises interest "every second". Camille's question is whether the frequency
matters. The precise answer is a **limit**: the value a quantity approaches as one of its inputs grows without
end.

## A value is a function of a rate

A **function** assigns to every input in its **domain** exactly one output. A deposit of $V_0$ at an annual
rate $r$ (a decimal), compounded $m$ times a year for $T$ years, is worth

$$
V(r) = V_0 \left(1 + \frac{r}{m}\right)^{mT}
$$

Each period adds $r/m$ of the balance, and there are $mT$ periods. Hold $V_0$, $m$ and $T$ fixed and $V$ is a
function of $r$ alone; hold $r$ fixed and it is a function of $m$. Its **graph** is the set of points
$(r, V(r))$.

The domain is where the formula means something. The growth factor $1 + r/m$ must be positive: at $r = -m$
each period destroys the whole balance, and below it a negative number raised to a fractional power is not a
real number (NumPy returns `nan`). So $V$ is defined for $r > -m$, negative rates included.

A function of a rate can be a `def` or, as in A1.5, a `lambda`, and NumPy evaluates it on a whole array of
inputs at once (A3.2):

```python
import numpy as np

value = lambda r, m: 1_000_000 * (1 + r / m) ** (m * 10)
m = np.array([1, 12, 365, 31_536_000])        # yearly, monthly, daily, every second
value(0.04, m)      # 1,480,244.28  1,490,832.68  1,491,792.00  1,491,824.67 (the last is wrong: see below)
```

## The limit of ever more frequent compounding

| Compounding | $m$ | Value after ten years (GBP) |
|---|---|---|
| yearly | 1 | 1,480,244.28 |
| monthly | 12 | 1,490,832.68 |
| daily | 365 | 1,491,792.00 |
| every second | 31,536,000 | 1,491,824.70 |
| continuously | $\infty$ | 1,491,824.70 |

The value rises with $m$, ever more slowly: yearly to monthly adds GBP 10,588, daily to every second GBP 32.69.
It is approaching a ceiling. We write $\lim_{m \to \infty} f(m) = L$ when $f(m)$ can be made as close to $L$ as
we like by taking $m$ large enough. For compounding, $\lim_{m\to\infty}(1 + r/m)^m = e^r$, with
$e = 2.71828\ldots$ Take logarithms and write $x = r/m$, which goes to 0 as $m$ grows:

$$
\ln\left(1 + \frac{r}{m}\right)^m = m \ln\left(1 + \frac{r}{m}\right) = r \cdot \frac{\ln(1 + x)}{x}
$$

As $x \to 0$, $\ln(1 + x)/x \to 1$ (it is the slope of $\ln$ at 1, as lesson B2.2 shows). So the
logarithm tends to $r$. The exponential is **continuous**, meaning $e^a$ is close to $e^b$ whenever $a$ is close
to $b$, so the growth factor tends to $e^r$, and continuous compounding is the limit:

$$
V = V_0\, e^{rT}
$$

Because $1 + x \le e^x$ for every $x$, $(1 + r/m)^{mT} \le e^{rT}$ for every $m$ and every $r > -m$: the limit
is approached from below, whatever the sign of the rate.

## Exponentials and logarithms

$e^x$ and $\ln x$ undo each other: $\ln e^x = x$, and $e^{\ln x} = x$ for $x > 0$. Three rules do most of the work:

$$
e^{a + b} = e^a e^b, \qquad \ln(ab) = \ln a + \ln b, \qquad \ln a^b = b \ln a
$$

They convert between compounding conventions. Two rates describe the same deposit when they grow it by the
same factor in a year. A rate $r$ compounded $m$ times a year matches the **continuously compounded rate** $r_c$
when $(1 + r/m)^m = e^{r_c}$, so

$$
r_c = m \ln\left(1 + \frac{r}{m}\right), \qquad r = m\left(e^{r_c/m} - 1\right)
$$

and the **effective annual rate** is $(1 + r/m)^m - 1$. At 4%, monthly compounding is 4.0742% effective and daily
4.0808%; 4% compounded yearly is $\ln 1.04 = 3.9221\%$ compounded continuously.

## A limit the computer cannot take

A float carries about 16 significant digits (A1.1). For large $m$, $1 + r/m$ needs more. At $m = 10^{17}$,
$1 + 4 \times 10^{-19}$ is stored as exactly 1.0, so `(1 + 0.04 / m) ** m` returns 1.0. Long before that, the
rounding of the base is magnified by the exponent: at every second it costs three pence on the Ashworths'
million, and at $10^{12}$ periods a year GBP 477.

The cure is to keep the small quantity small. `np.log1p(x)` computes $\ln(1 + x)$ and `np.expm1(x)` computes
$e^x - 1$, both accurately for tiny $x$, without ever forming $1 + x$:

```python
np.log(1 + 1e-20), np.log1p(1e-20)                          # 0.0 and 1e-20
value = 1_000_000 * np.exp(m * 10 * np.log1p(0.04 / m))      # accurate for any m
```

Subtracting nearly equal numbers does the same damage. $(e^x - 1)/x$ tends to 1 as $x \to 0$, but
`(np.exp(1e-12) - 1) / 1e-12` returns 1.000089: the subtraction has wiped out four digits, while
`np.expm1(1e-12) / 1e-12` returns 1.0000000000005.

## Limits that a formula hides

A savings plan that pays in $A$ at the end of each of $n$ periods, earning $r/m$ per period, is worth

$$
S(r) = A \, \frac{(1 + r/m)^n - 1}{r/m}
$$

At $r = 0$ the formula is $0/0$, yet a plan at 0% is worth exactly what was paid in, $nA$. That is the limit:
the fraction equals $1 + (1 + r/m) + \cdots + (1 + r/m)^{n-1}$, and each of those $n$ terms tends to 1. A function is
**continuous at a point** when its value there equals its limit there. An honest $S$ returns $nA$ at 0 and
computes the values near 0 without the cancellation. Code that crashes at 0%, or prints nonsense at
0.0000001%, has the mathematics right and the function wrong.

## Continuity and the intermediate value theorem

A bond's price is a function of its yield $y$. With cash flows $CF_k$ at $t_k$ years and $m$ coupons a year,

$$
P(y) = \sum_k CF_k \left(1 + \frac{y}{m}\right)^{-m t_k}
$$

$P$ is continuous and strictly decreasing on its domain $y > -m$. At $y = 0$ it is the plain sum of the cash
flows; as $y \to \infty$ it tends to 0; as $y \to -m$ from above it grows without bound. The **intermediate
value theorem** says that a continuous function takes every value between any two values it takes. So every
positive price is reached by exactly one yield, and an interval where the price is too high at one end and too
low at the other must contain it. That is the guarantee behind `brentq` (A3.11).

## The caveat

Every second against daily is GBP 32.69 over ten years on a million pounds; 4.25% against 4% is GBP 37,761.
The frequency is a footnote; the rate, the fees and the tax are the decision. And "continuous" is a model: a
real deposit pays interest on stated dates under stated conventions, and those are what the contract delivers.
