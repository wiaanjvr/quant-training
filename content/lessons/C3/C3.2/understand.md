# Cost of equity and cost of debt

Two analysts have valued Yarrow Provisions (YRP), a South African food retailer listed in rand. One worked in
rand, the other in dollars, and both discounted at 12.2 per cent. Tobias says at least one of them is wrong
before he has read either model. This lesson is why: a discount rate is the return investors could earn
elsewhere for the same risk, **in the same currency**, and each of its parts is a number you can look up or an
assumption you must state.

## The risk-free rate

The starting point is what a government pays to borrow for a long time in the currency of the cash flows. The
house choice is the 10-year government yield on the valuation date, from `yield_curves.csv`. Here, the date is
30 October 2026, the last day in the data.

Yields of a year and longer are **par yields** quoted with the coupon frequency of that market: semi-annual for
USD, GBP and ZAR, annual for EUR. The valuation lessons discount once a year, so convert a quoted yield $y$ paid
$f$ times a year to its **annual effective** rate:

$$
r_f = \left(1 + \frac{y}{f}\right)^{f} - 1
$$

| Currency | 10Y quoted | Coupons a year | $r_f$, annual effective |
|---|---|---|---|
| ZAR | 0.09186 | 2 | 0.09397 |
| USD | 0.04054 | 2 | 0.04095 |
| GBP | 0.03621 | 2 | 0.03654 |
| EUR | 0.03176 | 1 | 0.03176 |

The 3-month and 6-month points are money-market yields, simple interest on a day count (C1.4), and do not
convert this way. Using one in place of a long yield mixes two conventions.

## The cost of equity

Shareholders are paid last, so they demand more than the government pays. The capital asset pricing model
(CAPM) prices that extra return as the share's sensitivity to the market, its **beta** $\beta$, times the extra
return the whole equity market is expected to pay, the **equity risk premium** (ERP):

$$
r_E = r_f + \beta \times \text{ERP}
$$

- $\beta$ comes from `securities.csv`. It is an estimate: lesson B4 shows how a regression produces one and how
  noisy it is. Yarrow's is 0.56, a defensive food retailer.
- The ERP is an **assumption**. The firm's house figure is 5 percentage points over each currency's own
  government yield. Published estimates of the long-run premium range from about 3 to 7 points, and nothing in
  this lesson can tell you which is right. State it; never hide it.

For Yarrow in rand: $r_E = 0.09397 + 0.56 \times 0.05 = 0.12197$, which is where both analysts' 12.2 per cent
came from.

```python
r_f = (1 + 0.09186 / 2) ** 2 - 1      # 0.09397
r_e = r_f + 0.56 * 0.05               # 0.12197, in rand
```

## The cost of debt

Lenders are paid first, so they demand less than shareholders, but they still demand a premium over the
government. The question is what they would demand **today**. Three numbers look like answers; only one is:

| Candidate | Yarrow | What it is |
|---|---|---|
| a bond's coupon | 0.105 | the rate agreed when the bond was issued |
| interest expense / average debt | 0.062 | an accounting average of past borrowing terms |
| the yield to maturity of its bonds | 0.102 | what the market demands now |

Yarrow's book rate is below the rand government's own 9.4 per cent, which no rand company could borrow at today:
it describes old loans, not new ones. Use the market yield.

### Solving for a bond's yield

`bonds.csv` gives a **clean** price per 100 of face value. The buyer also pays the coupon earned since the last
coupon date, the **accrued interest**: the coupon per period times the fraction of the period that has passed,
counting actual days (ACT/ACT). The **dirty** price, clean plus accrued, is what the cash flows are worth.

With coupon dates stepped back from maturity, let $w$ be the fraction of the current period still to run. The
$j$-th remaining payment is $w + j - 1$ periods away, and at a quoted yield $y$:

$$
P_{\text{dirty}} = \sum_{j=1}^{m} \frac{CF_j}{(1 + y / f)^{\,w + j - 1}}
$$

There is no formula for $y$. But the price falls steadily as the yield rises, so exactly one yield fits, and
`scipy.optimize.brentq` (A3.11) finds it inside a bracket where the pricing error changes sign:

```python
from scipy.optimize import brentq

def error(y):
    return dirty_price(y, 0.105, 2, "2026-10-30", "2032-03-01") - (101.294 + 1.7113)

ytm = brentq(error, -0.5, 1.0)        # 0.101728, quoted semi-annually
```

Cross-check it: price the bond at the yield you found and confirm you get the dirty price back, and confirm the
bond at par on a coupon date yields its coupon. Then convert: Yarrow's 0.101728 is 0.104315 annual effective.
The gap over a government bond of the same maturity, about 1.5 points, is Yarrow's **credit spread**, the price of
its A rating.

Interest is deductible, so each unit of interest saves tax at the rate $t$. The cost that matters to the firm is
the **after-tax** cost of debt, $r_D(1 - t)$: for Yarrow, with its effective tax rate of 25.89 per cent,
$0.104315 \times (1 - 0.2589) = 0.0773$.

## A rand cash flow needs a rand rate

The rand risk-free rate is 5.3 points above the dollar one. Current inflation explains little of that: rand
inflation is 3.73 per cent a year and dollar inflation 2.59. The rest is what lenders charge for South Africa's
own risks, its BB credit rating and the uncertainty of its inflation. Everything in a rand discount rate is
priced in rand.

So the same risk has a different rate in each currency. The consistent conversion keeps the risk and swaps the
currency:

$$
1 + r_{\text{USD}} = (1 + r_{\text{ZAR}}) \times \frac{1 + r_{f,\text{USD}}}{1 + r_{f,\text{ZAR}}}
$$

Yarrow's 12.20 per cent in rand is 6.76 per cent in dollars. Discount rand cash flows at a dollar rate and you
overvalue them. Translate them into dollars at forward exchange rates, which already build in the rand's
weakness against the dollar, then discount at the rand rate, and you charge for that weakness twice.

The professional's caveat: every input here is an estimate or a convention, from the tenor of the risk-free rate
to the premium. Two careful analysts can differ by a point on the cost of equity, and a point is a great deal of
value. Consistency is not a guarantee of accuracy; it is the minimum.
