# Duration, convexity and interest rate sensitivity

The Whitcombes are retired and live on a ladder of sterling bonds: a 2028 gilt, three corporate bonds maturing
in 2029 and a 2031 gilt, worth GBP 1.79 million on 30 October 2026. Nothing in it is likely to default. Yet in
the firm's rate-shock scenario, in which sterling yields rise by about four points in three months, the ladder
loses 9.8% of its value. Camille wants every bond-holding family told in advance what a rise would cost them,
in money. B2.3 found a bond's slope and curvature as derivatives; this lesson turns them into the numbers a
desk quotes, and measures how far to trust them.

## Macaulay duration: when the money arrives

A bond's payments arrive at different times. Weight each payment's time $t_k$ by its share of the dirty price
$P$:

$$
D_{\text{mac}} = \frac{1}{P} \sum_k t_k \, CF_k \left(1 + \frac{y}{f}\right)^{-f t_k}
$$

This is the **Macaulay duration**, in years: the present-value-weighted average time to the money. A
zero-coupon bond has one payment, so its duration is its maturity. Coupons arrive earlier and pull the average
forward: the 3.75% gilt of 2057 (VHB022) matures in 30.5 years but has a duration of 18.4.

For a bond on a coupon date with $n$ periods left, a coupon $c/f$ per period and $i = y/f$, the sum has a
**closed form**, in periods:

$$
D_{\text{mac}} \cdot f = \frac{1 + i}{i} - \frac{1 + i + n\left(\frac{c}{f} - i\right)}{\frac{c}{f}\left[(1 + i)^n - 1\right] + i}
$$

A 10-year 4% bond paying twice a year, at a 5% yield, has $i = 0.025$, $n = 20$ and a duration of 16.51
periods, 8.26 years. Formulas like this are how durations were computed before computers, and they remain the
quickest check on a loop. With $c = 0$ the closed form reduces to $n$ periods, the zero-coupon answer.

## Modified duration and DV01

Differentiate the price with respect to the yield (B2.3): each term picks up $-t_k/(1 + y/f)$, so

$$
D_{\text{mod}} = -\frac{1}{P}\frac{dP}{dy} = \frac{D_{\text{mac}}}{1 + y/f}
$$

The **modified duration** is the proportional fall in price per unit rise in yield: a modified duration of
2.6 means about 2.6% of value for a one-point rise. In money, desks quote the **DV01**, the value lost for a
one basis point rise:

$$
\text{DV01} = D_{\text{mod}} \times V \times 0.0001
$$

where $V$ is the position's dirty value. DV01s add across positions. The Whitcombes' ladder has a DV01 of GBP
467, so a one-point rise in every yield costs about GBP 46,700.

| Holding | Value, GBP | Macaulay | Modified |
|---|---|---|---|
| 3.25% gilt 2028 | 608,722.17 | 1.96 | 1.93 |
| Fairlight Machinery 2029 | 392,911.73 | 2.69 | 2.63 |
| Harbour REIT 2029 | 301,861.17 | 2.54 | 2.47 |
| Lowther Offices 2029 | 255,988.10 | 2.64 | 2.54 |
| 1.875% gilt 2031 | 233,025.20 | 4.66 | 4.58 |
| the whole ladder | 1,792,508.38 | | 2.61 |

The account's modified duration is the value-weighted average of its bonds', but only for a move in which
every bond's yield rises by the same amount.

## Convexity and the second-order estimate

A tangent is a straight line and the price curve is not. The **convexity** is the second derivative per unit
of price,

$$
C = \frac{1}{P}\frac{d^2P}{dy^2} = \frac{1}{P\,(1 + y/f)^2} \sum_k t_k \left(t_k + \frac{1}{f}\right) CF_k \left(1 + \frac{y}{f}\right)^{-f t_k}
$$

in years squared, and B2.3's Taylor expansion gives the **duration-convexity approximation**:

$$
\frac{\Delta P}{P} \approx -D_{\text{mod}}\,\Delta y + \tfrac{1}{2}\, C\, \Delta y^2
$$

Every term of $C$ is positive, so the correction always works in the holder's favour: a rise costs less, and a
fall gains more, than duration alone says.

## How far the shortcut goes

For a one-point rise, the Whitcombes' ladder repriced loses GBP 45,923; duration alone says GBP 46,723 and the
second-order estimate GBP 45,912. For a short ladder and a small move, the shortcut is excellent.

The firm's rate-shock scenario is not small. In the alternative history of `v1/environments`, between 7 August
and 6 November 2024 the sterling two-year yield rose 403 basis points and the ten-year 392. Applied to today's
bonds:

| Account | Repriced | Duration only | With convexity |
|---|---|---|---|
| Whitcombe ladder, duration 2.6 | -9.8% | -10.5% | -9.7% |
| Sinclair gilts, duration 12.3 | -35.3% | -48.3% | -31.3% |

The first-order error grows with the square of the move and with convexity, the second-order error with the
cube. For the Sinclair gilts, duration alone is thirteen points out and convexity still leaves four. A shock
this size is repriced, bond by bond.

## What duration leaves out

- **The shape of the move.** One duration describes one common shift in every yield. In the scenario, short
  yields rose more than long ones; lesson C7.3 measures exposure to each part of the curve.
- **Time.** Duration falls as a bond ages: the 2046 gilt's falls from 16.5 to 15.8 years in a year at the
  same yield. Last year's figure is not this year's.
- **Spreads.** A corporate bond's yield can rise because its issuer looks riskier while government yields stand
  still; lesson C7.4 separates the two.

## The caveat

A duration is a sensitivity, not a forecast. "A one-point rise would cost GBP 46,000" says nothing about
whether rates will rise. And the loss is a loss of market value: a family holding every bond to maturity is
paid exactly what was promised. The number matters most to the family that may have to sell.
