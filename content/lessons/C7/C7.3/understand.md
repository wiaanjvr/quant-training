# Yield curves

Tobias has two dollar portfolios worth about USD 2 million each, built to have the same duration, 6.44. One
holds a single Treasury maturing in 2034. The other holds a 2029 Treasury and a 2056 Treasury. A one-point rise
in every yield costs them almost the same: 6.2% and 5.9%. But in his steepening scenario, with short yields
down and long yields up, the first gains 0.7% and the second loses 2.1%. One duration number hid where on the
curve each portfolio is exposed. This lesson builds the curve itself, and measures exposure to each part of it.

## Par, zero and forward rates

`yield_curves.csv` quotes each government curve at seven **tenors**. The 3M and 6M points are money-market
yields, simple interest on the currency's day count (C1.4). The 1Y to 30Y points are **par yields**: the coupon
at which a bond of that maturity would be priced at exactly 100.

A par yield mixes many payment dates into one number. The cleaner object is the **discount factor**
$P(t)$, today's value of 1 paid at time $t$. Two rates describe it, both continuously compounded here so that
they add up neatly (B2.1):

$$
z(t) = -\frac{\ln P(t)}{t}, \qquad f(t_1, t_2) = \frac{\ln P(t_1) - \ln P(t_2)}{t_2 - t_1}
$$

The **zero rate** $z(t)$ is the yield of a single payment at $t$. The **forward rate** $f(t_1, t_2)$ is the rate,
agreed today, for lending from $t_1$ to $t_2$. On 30 October 2026 the dollar 1y1y forward is 3.69% and the 5y5y
forward 4.27%.

## Bootstrapping

The quotes give the discount factors one at a time. The money-market points come straight from C1.4, with the
year fraction $\tau = t \times 365 / \text{basis}$ (360 for USD and EUR, 365 for GBP and ZAR):

$$
P(t) = \frac{1}{1 + y\,\tau}
$$

A par bond paying $c/f$ every $1/f$ years is worth exactly 1 per 1 of face value, so for maturity $T$ with
coupon dates $t_1, \ldots, t_n = T$:

$$
1 = \frac{c}{f}\sum_{k=1}^{n} P(t_k) + P(T) \quad\Rightarrow\quad P(T) = \frac{1 - \frac{c}{f}\sum_{k=1}^{n-1} P(t_k)}{1 + \frac{c}{f}}
$$

Every factor before $T$ is already known, so each new maturity needs only arithmetic. For the dollar 1Y,
$c = 0.03424$ and $P(0.5) = 0.983335$ from the 6M bill give $P(1) = 0.966617$. The firm's rule: interpolate the
par yields linearly in maturity onto every coupon date (each half year for USD, GBP and ZAR, each year for EUR),
then bootstrap date by date, out to 30 years.

```python
factors = {0.25: 1 / (1 + y3m * 0.25 * 365 / 360), 0.5: 1 / (1 + y6m * 0.5 * 365 / 360)}
for t in coupon_dates:                     # 1.0, 1.5, ..., 30.0
    c = np.interp(t, [1, 2, 5, 10, 30], par_yields) / 2
    factors[t] = (1 - c * sum(factors[u] for u in earlier_dates)) / (1 + c)
```

## Interpolation choices and their consequences

Between grid points the firm interpolates **log discount factors** linearly, which holds the forward rate
constant over each half year. Every interpolation is a choice, and the choice shows most in forward rates:

| Quantity | Effect of the interpolation |
|---|---|
| par yields at the pillars | none: reproduced exactly |
| zero rates | small, a few basis points between pillars |
| forward rates | large: jumps wherever the par curve bends |

The dollar six-month forward from 9.5 to 10 years is 4.48%; from 10 to 10.5 years it is 4.06%. A 42 basis point
jump at the 10Y pillar is not a market view: it is the corner in a straight-line par curve, magnified. Smoother
methods (splines) remove the corners and can introduce wiggles instead. Anyone quoting a forward should say
which curve it came from.

## Curve shapes and what moves them

The slope from 3M to 10Y classifies a curve: **normal** above +25 basis points, **inverted** below -25, **flat**
in between. The short end follows the central bank's policy rate and what markets expect of it; the long end
adds expectations further out and a **term premium** for tying money up. The dollar curve was inverted by 52
basis points at the end of 2023, with the policy rate at 5.25% and cuts expected; by 30 October 2026 the policy
rate is 3.5% and the curve is normal, +75. The rand curve is the steepest of the four today (+250, against +35
at the end of 2023), the price of lending to a BB-rated government for longer.

## Key-rate durations

Pricing a bond off the curve, $\sum CF_k\, P(t_k)$, gives a model price to compare with the market's (the gap is
how rich or cheap the bond is). It also lets you bump one part of the curve at a time. A **key-rate duration**
bumps one quote by $\pm 1$ basis point, rebuilds the curve, reprices:

$$
\text{KRD}_j = -\frac{P_{\text{up}} - P_{\text{down}}}{2\,P \times 0.0001}
$$

Because par yields are interpolated linearly, a bump at one pillar fades to zero at its neighbours: a triangle.
Tobias's two portfolios:

| Quote | 2Y | 5Y | 10Y | 30Y | Sum |
|---|---|---|---|---|---|
| bullet (2034) | 0.00 | 3.27 | 3.18 | 0.00 | 6.44 |
| barbell (2029 + 2056) | 1.41 | 0.26 | 0.07 | 4.70 | 6.44 |

The sums agree; the profiles do not. The change in value for any move of the quotes is close to
$-\sum_j \text{KRD}_j\, \Delta y_j$, so a steepener that lowers the 2Y and raises the 30Y helps the bullet
slightly and hurts the barbell. The sum is the duration to a parallel shift of every quote, close to but not
equal to a bond's own modified duration, which shifts its own yield.

## The caveat

A bootstrapped curve is a model fitted to seven quotes: between them it says what the interpolation says. And
a forward rate is not a forecast. It is the rate that can be locked in today, which includes a term premium;
the dollar 5y5y forward of 4.27% is not the market's prediction of five-year rates in 2031.
