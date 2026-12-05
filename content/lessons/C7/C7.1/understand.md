# Bond pricing and yield to maturity

The custodian's month-end valuation of the firm's 64 bonds disagrees with the firm's own on 33 of them. The
differences run from USD 28 on one position to GBP 54,000 on another, and "rounding" explains none of them.
Two valuations of the same bond can only be compared by rebuilding the price from what the bond promises to
pay. C1.5 priced bonds between coupon dates and C3.2 solved their yields with `brentq`; this lesson turns that
into an engine: cash flows as arrays, accrued interest on the conventions custodians actually use, and a
yield solver that is fast, and that knows where it can fail.

## A bond is a list of cash flows

A bond paying a coupon rate $c$ in $f$ payments a year has, after settlement, payments of $100c/f$ on each
remaining coupon date and 100 more with the last. With $w$ the fraction of the current coupon period still to
run (C1.5), the $k$-th remaining payment ($k = 0, 1, \ldots$) is $t_k = (w + k)/f$ years away, and at a yield
$y$ compounded $f$ times a year the **dirty price** is

$$
P(y) = \sum_k CF_k \left(1 + \frac{y}{f}\right)^{-f t_k}
$$

Held as two NumPy arrays, the whole sum is one expression, and broadcasting (A3) prices the bond at many
yields at once. The 3.25% gilt of 2028 (VHB017) has five payments left on 30 October 2026, the first in
0.0435 years:

```python
times = np.array([0.0435, 0.5435, 1.0435, 1.5435, 2.0435])
flows = np.array([1.625, 1.625, 1.625, 1.625, 101.625])
ys = np.array([0.02, 0.03, 0.04])
prices = (flows * (1 + ys[:, None] / 2) ** (-2 * times)).sum(axis=1)    # 103.97  101.97  100.02
```

## Clean, dirty and accrued

The buyer of a bond receives the whole of the next coupon, so they pay the seller the part already earned,
the **accrued interest**. The **dirty price** is what changes hands; the **clean price**, dirty less accrued,
is what the market quotes:

$$
\text{accrued} = \frac{100c}{f}(1 - w), \qquad P_{\text{clean}} = P_{\text{dirty}} - \text{accrued}
$$

Lowther Offices' 7.5% sterling bond (VHB029) pays 3.75 on Sunday 1 November 2026. At an unchanged yield of
8.0002%, its prices on either side of that date are:

| Settlement | Dirty | Accrued | Clean |
|---|---|---|---|
| Friday 30 October | 102.3953 | 3.7092 | 98.6860 |
| Monday 2 November | 98.7103 | 0.0207 | 98.6896 |

The dirty price falls by the coupon and the accrued interest resets; the clean price moves only by the pull
towards par. That is why prices are quoted clean, and why every price belongs to a **settlement date**: a
valuation made for the wrong day is out by a day's interest, or by a whole coupon across a payment date.
Payment dates here are not moved for weekends.

## Day counts for accrued interest

How "the part already earned" is measured is a convention of each market:

| Convention | Accrued counts | Used for |
|---|---|---|
| ACT/ACT | actual days elapsed over actual days in the period | gilts, Treasuries, euro government bonds; the firm's whole list |
| 30/360 | every month as 30 days, over 360/f days | US corporate bonds |
| ACT/365 | actual days elapsed over 365, times the annual coupon | some markets' bonds, and money-market deposits |

Northgate Brewing's 4.875% dollar bond (VHB045) is 182 days into a 184-day period on 30 October, or 179 days
of 180 on 30/360. Its accrued interest is 2.411005 per 100 on ACT/ACT and 2.423958 on 30/360: on USD 1.75
million of face value, USD 226.68. Neither number is a mistake. Two books valuing the same bond must use the
same convention, and a reconciliation's first job is to find out which each side used.

## Yield to maturity by Newton's method

The **yield to maturity** is the $y$ at which $P(y)$ equals the market's dirty price. There is no formula for
it. Bisection (C1.5) halves a bracket and needs 34 steps for ten decimal places; `brentq` (C3.2) is quicker.
**Newton's method** uses the slope as well. From a guess $y_n$, follow the tangent to the target price
$P^\ast$:

$$
y_{n+1} = y_n - \frac{P(y_n) - P^\ast}{P'(y_n)}, \qquad
P'(y) = -\sum_k t_k\, CF_k \left(1 + \frac{y}{f}\right)^{-f t_k - 1}
$$

with the derivative from B2.3's chain rule. For the 1.5% gilt of 2046 (VHB021), starting at its coupon,
the price errors at successive guesses are 30.25, 4.58, 0.158, 0.0002 and $3.5 \times 10^{-10}$: each step roughly
squares the error, so six steps reach the yield, 3.6616%.

Newton has two failure modes a solver for every bond must handle:

- **A bad start.** Where the price curve is nearly flat, at very high yields, the tangent can land far away:
  started at 30% the gilt's first step lands near $-2.5$, where $1 + y/f$ is negative and the price is not a
  number. Because $P$ falls and curves upwards (B2.3), Newton started below the answer creeps up to it
  without overshooting; started above, its first step can overshoot. Start from the coupon rate, keep every
  step above $-f$, and fall back on a bracket if a step misbehaves.
- **Negative yields.** A bond priced above the sum of its remaining payments has a negative yield. A
  zero-coupon EUR bond due June 2028 at 101.20 yields $-0.73\%$; euro government yields sat below zero from
  2015 to 2022. A search that starts at zero never finds it.

## Reading a yield

A yield to maturity is the internal rate of return of the dirty price against the promised payments. It is
the return only if the bond is held to maturity, every payment is made and each coupon is reinvested at the
same rate. Bonds that pay once and twice a year are compared through the annual effective rate
$(1 + y/f)^f - 1$ (C3.2): Northgate's 5.4789% is 5.5539% effective.

An account holding several bonds has one yield of its own: the single rate at which all of its promised
payments are worth what the account costs today. It is not the average of the bonds' yields, as the Master
challenge shows.

## The caveat

Reconciling two books makes them consistent; it does not make them right. If the firm and the custodian
took the same stale price from the same vendor, they would agree to the cent and both be wrong. The cash
flows and the conventions can be checked exactly. The price itself is a market observation, and the only
check on it is another, independent one.
