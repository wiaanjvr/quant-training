# Credit spreads

An adviser proposes Fenland Electric's 6.125% dollar bond of 2033 for a cautious client. It is rated BB and
yields 7.01%, about three points more than Treasuries of the same maturity. Eleanor's question is the right
one: what chance of default is that extra yield paying for? Answering it means measuring the spread properly,
turning it into a default probability under a stated assumption about recovery, and then being honest about what
that probability is.

## A spread to the whole curve

C1.5 measured a spread as a corporate bond's yield minus the yield of the nearest government bond. That compares
two bonds with different coupons and maturities. The cleaner measure discounts the corporate bond's own payments
on the government curve (C7.3) and asks what constant extra rate makes them worth its dirty price. That rate is
the **Z-spread** $s$:

$$
P_{\text{dirty}} = \sum_k CF_k \, P_{\text{gov}}(t_k)\, e^{-s t_k}
$$

Like the curve's zero rates, $s$ is continuously compounded. Fenland's Z-spread over the dollar curve on
30 October 2026 is 301.7 basis points. The firm's 40 corporate bonds, by rating:

| Rating | Median Z-spread | Bonds |
|---|---|---|
| A | 126 bp | 6 |
| BBB | 170 bp | 14 |
| BB | 327 bp | 12 |
| B | 471 bp | 8 |

The rand corporates are measured against the Republic of South Africa's curve, and that government is itself
rated BB: a spread over it is a premium over a borrower that is not risk-free.

## Spread duration

A corporate bond's yield can move because government yields move or because its spread does. The **spread
duration** is the sensitivity to the second:

$$
D_s = -\frac{1}{P}\frac{\partial P}{\partial s} = \frac{\sum_k t_k\, PV_k}{P}
$$

Because $e^{-st}$ differentiates to $-t\,e^{-st}$, it is a present-value-weighted average time, like a Macaulay
duration. Fenland's is 5.43 years: if the market's view of Fenland worsens and its spread widens by 50 basis
points while Treasuries stand still, the bond falls by about 2.7%. For a fixed-coupon bond, spread duration and
modified duration are close; for a floating-rate note, whose coupon resets with rates, they are not.

## Default as a hazard

Model default as arriving at a constant **hazard rate** $\lambda$: in any short interval $dt$, an issuer that has
survived so far defaults with probability $\lambda\,dt$. Then the probability of surviving to $t$ is
$S(t) = e^{-\lambda t}$, the probability of default within $T$ years is $1 - e^{-\lambda T}$, and, conditional on
surviving to the start of any year, the probability of defaulting during it is $1 - e^{-\lambda}$, the same every
year (B3's conditional probability).

A bond pays its coupon only if the issuer survives to its date; after a default the holder recovers a share
$R$ of face value. The firm assumes $R = 40\%$, received at the next payment date. Each payment's **expected**
value (B3's expectation) is then discounted on the government curve:

$$
P = \sum_k P_{\text{gov}}(t_k)\Big[CF_k\, S(t_k) + 100R\,\big(S(t_{k-1}) - S(t_k)\big)\Big], \qquad S(t_{-1}) = 1
$$

## The credit triangle

Solving that equation for $\lambda$ takes a root-finder. A shortcut comes from asking what a lender must be paid
per year to break even: losing $1 - R$ of the money at rate $\lambda$ costs about $\lambda(1 - R)$ a year, so

$$
s \approx \lambda (1 - R), \qquad \lambda \approx \frac{s}{1 - R}
$$

For Fenland, $\lambda \approx 0.03017 / 0.6 = 5.03\%$ a year; solving the pricing equation exactly gives 5.05%.
At 5% a year, the chance of default within five years is $1 - e^{-0.25} = 22\%$, and before 2033 about 29%.

## Risk-neutral is not real-world

That 22% is what the price implies if investors demand nothing beyond compensation for expected losses. They
demand more. Long-run agency studies put the average annual default rate of BB issuers at roughly 0.8%, which at
60% loss is an expected loss of about 0.5% a year. Fenland's spread pays 3.0. The other two and a half points
pay for bearing a risk that arrives in recessions, all at once, and for a bond that is harder to sell than a
Treasury. Probabilities backed out of prices are called **risk-neutral**: they are the right ones for pricing
and hedging, and they overstate how often companies actually default.

## The caveat

Every number here rests on assumptions. Recovery is a guess: 20% instead of 40% lowers the implied hazard from
5.0% to 3.8%. A constant hazard is a simplification, and a spread moves with the market's appetite for risk as
much as with the issuer. "The market prices a 22% chance of default" is a statement about prices, not a forecast
of Fenland's future.
