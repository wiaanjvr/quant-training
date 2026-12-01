# Integrals: accumulation

The Sinclair Trust pays its beneficiaries an income that arrives, in effect, continuously: a little every
day, at a rate in GBP a year that drifts with markets. Camille needs to know what that stream is worth today,
and Dev needs to reconcile the interest the trust's cash reserve has earned at a rate that changed every day.
Both are the same question asked of a rate: how much has it **accumulated**? The answer is an **integral**.

## The integral as accumulation

If something accrues at a rate $c(t)$ per year, the amount accrued between times $a$ and $b$ (in years) is

$$
\int_a^b c(t)\,dt
$$

the area under the graph of the rate. When the rate is constant it is just rate times time, $c\,(b - a)$. When
it varies, cut $[a, b]$ into $n$ slices of width $h = (b - a)/n$, treat the rate as constant on each slice and add
up: $\sum_i c(t_i)\,h$, a **Riemann sum**. As $h \to 0$ the sums approach the integral, another limit (B2.1).

Interest is an accumulation of a rate. A balance $V$ earning a continuously compounded rate $r(t)$ grows over a
short time $dt$ by $V\,r(t)\,dt$, so $\ln V$ grows by $r(t)\,dt$, and over the whole period

$$
V(T) = V(0)\,\exp\!\left(\int_0^T r(t)\,dt\right)
$$

B2.1's $V_0 e^{rT}$ is the case of a constant rate. The integral in the exponent is the **accumulated rate**;
divided by $T$ it is the average rate over the period.

## The fundamental theorem of calculus

Accumulation and rate of change undo each other. If $F'(t) = f(t)$ then

$$
\int_a^b f(t)\,dt = F(b) - F(a), \qquad\text{and}\qquad \frac{d}{dT}\int_a^T f(t)\,dt = f(T)
$$

The first statement computes an integral from an **antiderivative** $F$; the second says that the rate at which
an accumulation grows is the integrand. For example $-e^{-rt}/r$ has derivative $e^{-rt}$ (chain rule, B2.3), so

$$
\int_0^T e^{-rt}\,dt = \frac{1 - e^{-rT}}{r}
$$

which tends to $T$ as $r \to 0$, like the savings plan of B2.1. Read the second statement backwards and a rate is
the derivative of an accumulation: the slope of a running total of interest is the rate being paid.

## The present value of a continuous stream

Income arriving at $c(t)$ GBP a year is worth $c(t)\,\text{DF}(t)\,dt$ today for each instant, where
$\text{DF}(t) = \exp\!\left(-\int_0^t r(\tau)\,d\tau\right)$ is the discount factor built from the rate path, so

$$
PV = \int_0^T c(t)\,\text{DF}(t)\,dt
$$

With a constant income $c$ and a constant rate $r$ this is $c\,(1 - e^{-rT})/r$: GBP 120,000 a year for ten years
at 4% is worth GBP 989,039.86. This lesson uses continuously compounded rates, an exception to the house
conventions, because an income paid at every instant has to be discounted at an instantaneous rate.

## Numerical integration

Rates from data and incomes that drift have no antiderivative to hand, so the integral is computed from
values. On each slice of width $h$:

| Rule | One slice from $t$ to $t + h$ | Error of the total |
|---|---|---|
| left Riemann sum | $h\,f(t)$ | proportional to $h$ |
| midpoint | $h\,f(t + h/2)$ | proportional to $h^2$ |
| trapezoid | $\tfrac{h}{2}\big(f(t) + f(t + h)\big)$ | proportional to $h^2$ |
| Simpson (slices in pairs) | $\tfrac{h}{3}\big(f(t) + 4f(t + h) + f(t + 2h)\big)$ per pair | proportional to $h^4$ |

The trapezoid is exact for straight lines, and Simpson's parabolas are exact even for cubics. For
$\int_0^{10} e^{-0.04t}\,dt$, doubling the slices from 10 to 20 halves the left sum's error (0.166 to 0.083),
quarters the trapezoid's (0.00110 to 0.00027) and divides Simpson's by sixteen ($1.2 \times 10^{-7}$ to
$7.3 \times 10^{-9}$). With NumPy each rule is one vectorised sum over a grid from `np.linspace(a, b, n + 1)`
(A3.1). Libraries do the same: `np.trapezoid(y, x)` applies the trapezoid rule to sampled points, and
`scipy.integrate.quad(f, a, b)` adapts its slices until its own error estimate is tiny, returning
`(value, error_estimate)`.

```python
import numpy as np
from scipy.integrate import quad

value, error = quad(lambda t: 120_000 * np.exp(-0.04 * t), 0, 10)    # 989039.86..., about 1e-8
```

## The rule must match the money

Data comes as points, and a rule is an assumption about the path between them. A bank account that pays each
calendar day the rate published on the previous business day has a **step function** for a rate: flat from
Friday to Monday. Its accumulated rate is exactly a left sum over calendar days, rate times one day each. A
trapezoid over the business days would assume the rate glided in a straight line over the weekend, which no
account pays. Interpolating with `interp1d(..., kind="previous")` builds the step; `kind="linear"` builds the
trapezoid's line (A3.11).

## The caveat

An integral computed to ten digits is only as good as the rate path and the income path inside it, and for a
future stream both are assumptions. Quote the method's error and the assumptions' together: the first is
usually tiny, the second never is.
