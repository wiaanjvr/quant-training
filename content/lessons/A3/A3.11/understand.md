# SciPy: the scientific toolbox

The Iyer Family Trust's statement says the portfolio returned 25.7% this year. The trustees took £5,100 out
every month and paid £220,000 in during September, and they want to know what **their money** earned. That
is a different question, and no spreadsheet formula answers it, because the answer is a number you have to
search for. SciPy is the library of such searches, and of the other tools a numerical analyst reaches for
every week: distributions and interpolation.

## Two honest returns

Suppose a portfolio gains 20% in its first year and loses 10% in its second. Family A invests 100 at the
start. Family B invests 100 at the start and adds 1,000 at the end of the first year, just before the fall.

| | Family A | Family B |
|---|---|---|
| Portfolio return, both years chained | 1.20 × 0.90 − 1 = 8.0% | 8.0% |
| Annualised | 3.92% a year | 3.92% a year |
| What their own money earned, a year | 3.92% | **−7.72%** |

The **time-weighted return** (TWR) chains the returns between flows, so it ignores how much money was in
the portfolio at each moment: it measures the manager. The **money-weighted return** (MWR) weights each
period by the money actually invested, so it measures the family's experience, including the timing of their
own deposits and withdrawals. Family B put most of its money in just before the bad year. Had the bad year
come first, the same deposit would have earned B 17.09% a year. Neither number is wrong: they answer
different questions.

## The money-weighted return is a root

The MWR is the single annual rate $r$ that makes the family's dated cash flows worth nothing in total:

$$\sum_{i} \frac{CF_i}{(1 + r)^{t_i}} = 0, \qquad t_i = \frac{d_i - d_0}{365}$$

$CF_i$ is the $i$-th cash flow **from the family's point of view**: money paid in is negative, money taken
out is positive, and the closing value counts as positive on the closing date, as if they had taken
everything out. $d_i$ is its date and $d_0$ the first date, so $t_i$ is in years, and irregular dates are no
trouble. The left-hand side is the **net present value** (NPV) at rate $r$. This is the internal rate of
return; spreadsheets call the dated version XIRR.

```python
import numpy as np

times = np.array([0.0, 0.5, 1.0])                 # years since the first flow
amounts = np.array([-1_000_000, -200_000, 1_300_000])

def npv(rate):
    return np.sum(amounts / (1 + rate) ** times)  # one vectorised line, no loop
```

With $r$ in the exponent of every term, there is no algebra that isolates it. You search for it.

## Finding the root with brentq

`scipy.optimize.brentq(f, a, b)` finds a root of `f` between `a` and `b`. It needs a **bracket**: `f(a)` and
`f(b)` must have opposite signs, so that a continuous `f` must cross zero between them. Given that, it is
guaranteed to converge, and fast.

```python
from scipy.optimize import brentq

rate = brentq(npv, -0.99, 10.0)          # between -99% and +1,000% a year
rate = brentq(lambda r: -100 + 110 / (1 + r), -0.99, 10.0)   # 0.10
```

A `lambda` fixes the arguments that are not the rate, so a general `npv(rate, times, amounts)` can be handed
to `brentq` as a function of one variable.

**No sign change, no answer.** If `f(a)` and `f(b)` have the same sign, `brentq` raises
`ValueError: f(a) and f(b) must have different signs`. For an MWR this usually means one of two things: the
bracket is too narrow (a few days' holding can annualise to thousands of per cent), or every flow has the same
sign, which no rate can balance. That is almost always a sign flipped in the data, and the right response is
an error, not a number.

**More than one root.** When the flows change sign more than once, the NPV can cross zero more than once.
Pay 100 now, receive 230 in a year, pay 132 in two years: both 10% and 20% solve the equation, and `brentq`
returns whichever its bracket encloses. A family account where money goes in early and the value comes out
at the end has one root; withdrawals between deposits can create more. Count the sign changes, and say which
root you report.

`scipy.optimize` also **minimises**: `minimize_scalar(f, bounds=(a, b), method="bounded")` finds the lowest
point of a function. Root finding asks where a function is zero; minimising asks where it is smallest.

## Annualising irregular dates

Because $t_i$ is in years, $r$ is an **annual** rate. For a period shorter than a year, the figure a client
should see is the return over the period actually held:

$$R_{\text{period}} = (1 + r)^{\text{days}/365} - 1$$

The Iyers' MWR for these ten months is about 31.8% a year, which is 25.8% over the 303 days. Quoting the
annualised figure would claim a year that has not happened.

## scipy.stats: describing the ride

```python
from scipy import stats

stats.describe(returns)                    # count, min and max, mean, variance, skewness, kurtosis
stats.skew(returns)                        # asymmetry: negative means a longer left tail
stats.kurtosis(returns)                    # EXCESS kurtosis by default: a normal distribution gives 0
stats.norm.cdf(-0.03, loc=mean, scale=sd)  # P(day <= -3%) if returns were normal
df, loc, scale = stats.t.fit(returns)      # a Student t: a normal with heavier tails
stats.t.cdf(-0.03, df, loc, scale)
```

Both `skew` and `kurtosis` default to the plain (biased) estimates; pandas' `.skew()` and `.kurt()` apply a
small-sample correction, so the two disagree slightly. Over three years the Iyer account had six days of −3%
or worse in 779. A normal distribution with the same mean and standard deviation expects about one and a
half; the fitted t expects about seven. Daily returns are not normal, and no test can show that they are:
`stats.normaltest` can reject normality, never prove it.

## scipy.interpolate: between quoted points

The firm quotes sterling deposit rates at 1, 3, 6, 12 and 24 months. A family parking cash for 7 months
needs a rate between quotes:

```python
from scipy.interpolate import interp1d

curve = interp1d([1, 3, 6, 12, 24], [0.0380, 0.0390, 0.0395, 0.0385, 0.0370])
curve(7)        # 0.03933..., a straight line between the 6- and 12-month quotes
curve(36)       # ValueError: outside the quoted range
```

`interp1d` raises outside the range by default, which is the honest behaviour. `np.interp` silently returns
the end value instead, and `CubicSpline` extrapolates by default. Ask the extrapolating version for 120
months and it confidently answers 2.5%, a number nobody quoted. Interpolation is an assumption about the
path between known points; extrapolation is a guess with a decimal point.

## The caveat

An MWR is the family's experience, shaped by decisions the manager did not make. It cannot rank managers or
compare families, and a root computed to ten decimal places is only as right as the flows and the closing
value that went into it.
