## A "safe" fund that fell 12%

The Sinclair Trust is a cautious family trust. Its previous adviser put a large part of it in a fund of
long-dated UK government bonds (gilts) because they were "safe". In a year when interest rates rose, the
fund lost about 12%. The UK government paid every coupon on time; nothing defaulted. Eleanor wants every
adviser at the firm able to explain how a safe borrower's bonds can lose an eighth of their value, and how
that risk differs from the risk in a company's bonds.

## What a bond is

A **bond** is a loan cut into tradeable pieces. The issuer borrows the **face value** (par), quoted per 100,
pays a **coupon** of $100 \times c / f$ every period, where $c$ is the annual coupon rate and $f$ the number
of coupons a year, and repays the face value at **maturity**. Bonds are sold to investors in the primary
market, usually close to 100, and then trade between investors in the secondary market (C1.2) at whatever
price the market sets. The coupon never changes. The price does.

## Price from yield

The **yield to maturity** $y$ is the single annual rate, compounded at the coupon frequency, at which the
bond's cash flows are worth its price. On a coupon date, with $n$ coupons left:

$$
P = \sum_{k=1}^{n} \frac{100 \, c / f}{(1 + y/f)^{k}} + \frac{100}{(1 + y/f)^{n}}
$$

Each cash flow is discounted for the time until it is paid: the time value of money from C1.4, compounding
twice a year for USD, GBP and ZAR bonds and once a year for EUR bonds. A 10-year 4% bond paying
semi-annually is worth exactly 100 at a 4% yield, 92.21 at 5% and 108.58 at 3%:

| Coupon against yield | Price | Called |
|---|---|---|
| coupon = yield | 100 | at par |
| coupon < yield | below 100 | at a discount |
| coupon > yield | above 100 | at a premium |

## Why prices fall when yields rise

The cash flows are fixed. A higher yield divides every one of them by a larger number, so the price falls,
and the further away a cash flow is, the more often it is divided. The same 4% bond, repriced from a 4% to a
5% yield:

| Maturity | Price at 4% | Price at 5% | Change |
|---|---|---|---|
| 2 years | 100.00 | 98.12 | -1.9% |
| 10 years | 100.00 | 92.21 | -7.8% |
| 30 years | 100.00 | 84.55 | -15.5% |

That is the whole of the Sinclair Trust's story. A long gilt fund holds mostly distant cash flows, so a
rise in yields cuts its value far more than the coupons it pays in a year can make up. C7 turns this
sensitivity into a single number, duration; here you measure it by repricing.

## Between coupon dates: clean and dirty

Bonds rarely change hands on a coupon date. The buyer receives the whole next coupon, so the buyer pays the
seller the part of it earned so far, the **accrued interest**. With $w$ the fraction of the current coupon
period still to run (days from settlement to the next coupon over days in the period, ACT/ACT):

$$
P_{\text{dirty}} = \sum_{k=0}^{n-1} \frac{C_k}{(1 + y/f)^{w + k}}, \qquad
\text{accrued} = \frac{100 \, c}{f} (1 - w), \qquad
P_{\text{clean}} = P_{\text{dirty}} - \text{accrued}
$$

where $C_k$ is the $k$-th remaining cash flow (the last includes the 100). Markets quote the **clean**
price, which does not jump on coupon dates; the buyer pays the **dirty** price. The firm's `bonds.csv` holds
clean prices for settlement on 30 October 2026.

## Yield from price: bisection

There is no formula that turns a price back into a yield, so the firm searches for it. **Bisection** works
because the price always falls as the yield rises:

1. **Bracket** the answer. At a yield of 0 the price is the plain sum of the cash flows; at 100% it is close
   to nothing. If the market price is not between those two prices, no yield in the bracket fits: say so.
2. **Halve** the bracket. Price the bond at the midpoint. If that price is above the market price, the yield
   must be higher, so the midpoint becomes the new low end; otherwise it becomes the new high end.
3. **Stop** when the bracket is narrower than the tolerance, and return its midpoint.

Each step halves the bracket, so getting from a width of 1 to $10^{-10}$ takes 34 steps. The tolerance is the
precision you promise: the firm reports yields to a hundredth of a basis point, so it searches to $10^{-10}$.

## Credit: ratings and spreads

A company can fail to pay. **Credit ratings** are agencies' opinions of how likely that is. On the firm's
scale, AAA, AA, A and BBB are **investment grade**; BB and B are **high yield**. The **spread** is a
corporate bond's yield minus the yield of a government bond in the same currency with a similar maturity, in
basis points. In the firm's data the median spread is about 130 bps for A, 175 for BBB, 345 for BB and 485
for B.

A spread is a promise, not an expected return. It pays for the expected loss from default (the chance of
default times the share of the money lost), for the uncertainty around it, and for being harder to sell. A
bond yielding 4.9 percentage points over gilts, from an issuer with a 3% chance a year of defaulting and
losing 60% if it does, gives up 1.8 points of that a year on average, and the defaults come all at once. In
South Africa the government itself is rated BB, so a spread over the ZAR government measures risk over a
borrower that is not risk-free.

## The caveat

A yield to maturity assumes the bond is held to maturity and every coupon is reinvested at the same yield.
A gilt is safe from default, not from price changes: hold it to maturity and you receive exactly what was
promised; sell it next year and you receive whatever the market then pays. "Safe" always needs the words
"from what" after it.
