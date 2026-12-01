# Derivatives: sensitivity

Tobias values Fenwick Medical at EUR 10,646 million, discounting his forecast of its free cash flow at 7.5% a
year. At 7.6% the same forecast is worth EUR 10,435 million: a tenth of a percentage point moves the answer
by more than EUR 200 million. He wants that sensitivity as a number he can quote and check. The number is a
**derivative**.

## The derivative is a limit

The **difference quotient** $\dfrac{f(x + h) - f(x)}{h}$ is the slope of the line through two points of the
graph of $f$: the change in output per unit change in input. Shrink $h$ and the two points close in. The
**derivative** is the limit (B2.1):

$$
f'(x) = \lim_{h \to 0} \frac{f(x + h) - f(x)}{h}
$$

the slope of the tangent at $x$, also written $\dfrac{df}{dx}$. For a single payment of 100 a year from now,
$f(r) = 100/(1 + r)$, the quotients at $r = 0.05$ are -82.82, -89.85, -90.62 and -90.69 for $h$ = 0.1, 0.01,
0.001 and 0.0001, closing in on $f'(0.05) = -100/1.05^2 = -90.70$.

A derivative has units: output per unit of input. A rate is a decimal, so $f'(r)$ is money per unit of rate,
and one basis point is 0.0001 of a unit. Here a one basis point rise lowers the value by about
$90.70 \times 0.0001 = 0.0091$.

## The rules

Each rule follows from the limit. For example, $((x+h)^2 - x^2)/h = 2x + h$, which tends to $2x$. B2.1's limit
$\ln(1 + x)/x \to 1$ is another: it is the difference quotient of $\ln$ at 1, so the slope of $\ln$ there is 1,
as the rule $1/x$ below says.

| Function | Derivative |
|---|---|
| a constant | $0$ |
| $x^n$, for any real $n$ | $n x^{n-1}$ |
| $e^x$ and $\ln x$ | $e^x$ and $1/x$ |
| a constant times $f(x)$, and $f(x) + g(x)$ | the constant times $f'(x)$, and $f'(x) + g'(x)$ |
| $f(x)\,g(x)$ (product rule) | $f'(x)\,g(x) + f(x)\,g'(x)$ |
| $f(x)/g(x)$ (quotient rule) | $\big(f'(x)\,g(x) - f(x)\,g'(x)\big)/g(x)^2$ |

Two consequences you will use constantly: $\dfrac{d}{dr}(1 + r)^{n} = n(1 + r)^{n-1}$, since $1 + r$ moves
exactly as $r$ does, and $\dfrac{d}{dr}(r - g_\infty)^{-1} = -(r - g_\infty)^{-2}$. Lesson B2.3's chain rule explains why
an inside that moves at a different speed adds a factor.

## Tobias's valuation, differentiated

The valuation discounts $N$ years of forecast free cash flow to the firm, $\text{FCFF}_k$ at the end of year $k$,
at the discount rate $r$ (the $r_{\text{WACC}}$ of lesson C3.3), and adds a terminal value for every year after
$N$, growing at $g_\infty < r$ for ever:

$$
V(r) = \sum_{k=1}^{N} \text{FCFF}_k\,(1 + r)^{-k} + \text{FCFF}_N\,(1 + g_\infty)\,(r - g_\infty)^{-1}(1 + r)^{-N}
$$

The sum rule differentiates term by term. Each forecast year needs the power rule; the terminal term is a
product of two functions of $r$, so it needs the product rule:

$$
V'(r) = -\sum_{k=1}^{N} k\,\text{FCFF}_k\,(1 + r)^{-k-1}
- \text{FCFF}_N (1 + g_\infty)\Big[(r - g_\infty)^{-2}(1 + r)^{-N} + N (r - g_\infty)^{-1}(1 + r)^{-N-1}\Big]
$$

For Fenwick Medical, $V'(0.075) = -215{,}392$ EUR million per unit of rate: about EUR 21.5 million per basis
point, and EUR 215 million for a tenth of a point. The sign says that value falls as the rate rises. The
terminal bracket says where the sensitivity comes from: as $r$ approaches $g_\infty$, the term
$(r - g_\infty)^{-2}$ grows without bound, so a valuation whose discount rate sits close to its terminal growth
is extremely sensitive to both.

## Finite differences

When a formula is too tangled to differentiate, or you want to check a derivative you have worked out, stop
the limit at a small **step** $h$, an absolute amount added to the input:

$$
\text{forward: } \frac{f(x + h) - f(x)}{h} \qquad\qquad \text{central: } \frac{f(x + h) - f(x - h)}{2h}
$$

They are not equally good. The forward difference is out by about $\tfrac{h}{2} f''(x)$, proportional to $h$;
the central difference by about $\tfrac{h^2}{6} f'''(x)$, proportional to $h^2$. Lesson B2.3 derives both. You
can see them in the numbers: for $e^x$ at 0.5, halving $h$ from 0.01 to 0.005 halves the forward error (0.0083
to 0.0041) and quarters the central one (0.0000275 to 0.0000069).

```python
import numpy as np

forward = lambda f, x, h: (f(x + h) - f(x)) / h
central = lambda f, x, h: (f(x + h) - f(x - h)) / (2 * h)
central(np.exp, 0.5, 1e-5) - np.exp(0.5)      # about 2e-11
```

## Truncation against rounding

Smaller is not always better. Each value of $f$ is stored with a relative error of about
$\varepsilon = 2.2 \times 10^{-16}$ (A1.1), so the numerator carries an error of about $\varepsilon\,|f(x)|$ however
small $h$ is, and dividing by $h$ magnifies it. The total error of a forward difference is roughly

$$
\frac{h}{2}\,\lvert f''(x)\rvert + \frac{\varepsilon\,\lvert f(x)\rvert}{h}
$$

The first part, the **truncation error**, falls as $h$ shrinks; the second, the **rounding error**, rises.
Plotted against $h$ on log scales the error is a V, and the best step sits at the bottom. For Fenwick Medical
the forward difference is best near $h = 10^{-9}$ and the central near $10^{-7}$:

| Step $h$ | Forward, relative error | Central, relative error |
|---|---|---|
| $10^{-4}$ (one basis point) | $2 \times 10^{-3}$ | $4 \times 10^{-6}$ |
| $10^{-7}$ | $2 \times 10^{-6}$ | $1 \times 10^{-10}$ |
| $10^{-9}$ | $5 \times 10^{-9}$ | $9 \times 10^{-9}$ |
| $10^{-13}$ | $3 \times 10^{-4}$ | $6 \times 10^{-5}$ |

The central difference reaches its best at a much larger step, where it is far less exposed to rounding, so it
is the safer default. A useful rule: a central step of about $10^{-5}$ to $10^{-6}$ times the scale on which
$f$ changes.

## What a professional adds

A derivative is a local statement. EUR 21.5 million per basis point is excellent for a ten basis point
question; for a two-point move the slope itself changes (B2.3 measures by how much). And a sensitivity is
exact only about the model: it tells Tobias how much his number depends on the discount rate, not whether the
forecast behind it is right.
