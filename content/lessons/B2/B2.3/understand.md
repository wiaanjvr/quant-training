# The chain rule and Taylor approximation

Ingrid's stress test asks what every holding would be worth if yields jumped by a percentage point overnight.
Repricing one bond is easy; repricing every holding under every scenario, every morning, is not. She wants
two numbers per holding that answer any small shock in a single line of arithmetic. They are a first and a
second derivative, and the line of arithmetic is a **Taylor approximation**. Getting the derivatives needs
the **chain rule**.

## The chain rule

When a function is applied to the output of another, $f(g(x))$, a small change in $x$ moves $g$ by about
$g'(x)$ per unit, and each unit of change in $g$ moves $f$ by about $f'(g(x))$. The two rates multiply:

$$
\frac{d}{dx} f\big(g(x)\big) = f'\big(g(x)\big)\, g'(x)
$$

the derivative of the outside, evaluated at the inside, times the derivative of the inside.

| Function of $y$ | Outside and inside | Derivative |
|---|---|---|
| $e^{-yt}$ | $e^u$, $u = -yt$ | $-t\, e^{-yt}$ |
| $\left(1 + \frac{y}{m}\right)^{-n}$ | $u^{-n}$, $u = 1 + \frac{y}{m}$ | $-\frac{n}{m}\left(1 + \frac{y}{m}\right)^{-n-1}$ |
| $\ln\!\left(1 + \frac{y}{m}\right)$ | $\ln u$, $u = 1 + \frac{y}{m}$ | $\frac{1}{m}\left(1 + \frac{y}{m}\right)^{-1}$ |
| $\ln V(y)$ | $\ln u$, $u = V(y)$ | $V'(y) / V(y)$ |

The rule for $(1 + r)^n$ in B2.2 was the case where the inside moves exactly as $r$ does, so its derivative is 1.
With $m$ coupons a year the inside $1 + y/m$ moves only $1/m$ as fast, and the factor $1/m$ appears. The last
row is worth remembering: the proportional sensitivity $V'/V$ is the derivative of $\ln V$.

## A bond's slope and curvature

A bond with cash flows $CF_k$ at $t_k$ years and $m$ coupons a year is priced at yield $y$ as (B2.1)

$$
P(y) = \sum_k CF_k \left(1 + \frac{y}{m}\right)^{-m t_k}
$$

The chain rule, with $n = m t_k$, gives each term's derivative, and the sum rule adds them:

$$
P'(y) = -\sum_k t_k\, CF_k \left(1 + \frac{y}{m}\right)^{-m t_k - 1}
$$

The **second derivative** $P''(y)$ is the derivative of $P'(y)$: the rate at which the slope itself changes.
Applying the chain rule once more:

$$
P''(y) = \sum_k t_k \left(t_k + \frac{1}{m}\right) CF_k \left(1 + \frac{y}{m}\right)^{-m t_k - 2}
$$

Every term is positive, so $P'' > 0$: the price curve bends upwards. Where $f'' > 0$ a function is **convex** and
its slope increases; where $f'' < 0$ it is concave. For a bond it means the price rises more when yields fall
than it falls when they rise by the same amount.

Divided by the price, these are the two numbers Ingrid wants. The **modified duration**
$D_{\text{mod}} = -P'(y)/P(y)$ is the proportional fall in price per unit rise in yield; the **convexity**
$C = P''(y)/P(y)$ measures the bend. For the 1.5% gilt of 2046 (VHB021) at its yield of 3.66%:
$D_{\text{mod}} = 16.17$ and $C = 303.4$.

The second derivative has a finite difference too, built from three points:

$$
f''(x) \approx \frac{f(x + h) - 2 f(x) + f(x - h)}{h^2}
$$

Its truncation error is proportional to $h^2$, but dividing by $h^2$ magnifies rounding badly, so its best step
is larger than a first difference's: around $10^{-4}$ times the scale on which $f$ changes.

## Taylor approximation

Near a point $x$, a smooth function looks like its tangent line, and a little further out like a parabola:

$$
f(x + \Delta) \approx f(x) + f'(x)\,\Delta + \tfrac{1}{2} f''(x)\,\Delta^2
$$

The first two terms are the **first-order** approximation; adding the third gives the **second-order** one. The
error of each is about the size of the first term left out: roughly $\tfrac{1}{2}f''\Delta^2$ for first order
and $\tfrac{1}{6}f'''\Delta^3$ for second. Halving the shock divides the first-order error by about four and the
second-order error by about eight.

Divided by the price, the approximation for a bond under a parallel shock $\Delta y$ is

$$
\frac{\Delta P}{P} \approx -D_{\text{mod}}\, \Delta y + \tfrac{1}{2}\, C\, \Delta y^2
$$

| Gilt 2046, shock | Repriced | First order | Second order |
|---|---|---|---|
| +100 bp | -14.75% | -16.17% | -14.65% |
| -100 bp | +17.79% | +16.17% | +17.69% |
| +300 bp | -37.19% | -48.51% | -34.86% |

The first-order estimate is symmetric and wrong in both directions by about 1.5 points; curvature fixes most
of it. At 300 basis points even the second-order estimate drifts by more than two points.

Taylor also settles B2.2's promise. Write $f(x \pm h) = f(x) \pm h f'(x) + \tfrac{h^2}{2} f''(x) \pm \tfrac{h^3}{6} f'''(x) + \cdots$.
The forward difference is then $f'(x) + \tfrac{h}{2}f''(x) + \cdots$, an error proportional to $h$. In the central
difference the $f''$ terms cancel, leaving $f'(x) + \tfrac{h^2}{6}f'''(x) + \cdots$.

## Exponentials under the chain rule

Measured with a continuously compounded yield $y_c$ (B2.1), a cash flow at $t$ is discounted by $e^{-y_c t}$, so

$$
P(y_c) = \sum_k CF_k\, e^{-y_c t_k}, \qquad P'(y_c) = -\sum_k t_k\, CF_k\, e^{-y_c t_k}, \qquad P''(y_c) = \sum_k t_k^2\, CF_k\, e^{-y_c t_k}
$$

Here $-P'(y_c)/P(y_c)$ is exactly the present-value-weighted average time of the payments. When a quantity depends
on $y$, and $y$ in turn on something else, the chain rule converts a sensitivity to one into a sensitivity to
the other: multiply by the inner derivative, and for a second derivative use
$\frac{d^2}{dx^2} f(g(x)) = f''(g(x))\,g'(x)^2 + f'(g(x))\,g''(x)$.

## The caveat

Two numbers per bond describe a parallel shock of moderate size. They say nothing about a curve that twists,
with short yields rising and long ones falling, nor about a credit spread that widens for one issuer, and their
error grows with the cube of the shock. A stress test built on them should say so, and reprice the
scenarios that matter most.
