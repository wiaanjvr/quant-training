## A share, a split, and a statement that panicked

The Hartwell Family Office holds 4,000 shares in Pellow Instruments, a UK maker of laboratory scales that the
family brought with them from their previous manager. On 15 June 2026 their statement showed the holding
"down 49.8% overnight". Nothing had happened to the company. It had split its shares two for one, and the
report compared a price per old share with a price per new share.

To fix the report, you need four ideas: what a share is, what a return should count, what corporate
actions do to a price history, and how a market index is built from many shares.

## What a share is

A share is a fractional claim on a company's equity: whatever is left for the owners after everyone else
(employees, suppliers, lenders, the tax authority) has been paid. It carries a vote, and a right to
dividends **if** the board declares them. Dividends are a choice, not an obligation, which is the
difference between a shareholder and a lender.

**Market capitalisation** is the market's price for all of the equity:

$$
\text{market cap} = P \times N
$$

where $P$ is the price per share and $N$ the number of shares in issue. Pellow at GBP 30.21 with 18.4
million shares is worth about GBP 556 million. Market cap is the value of the *equity*. A company that also
owes money is worth more than its market cap to anyone buying the whole business, and C3 deals with that.

## Price return and total return

The firm's simple return, as a decimal, is

$$
r = \frac{P_1}{P_0} - 1
$$

That is a **price return**. It ignores what the share paid out. A shareholder who received a dividend $D$
per share during the period earned the **total return**

$$
R = \frac{P_1 + D}{P_0} - 1
$$

Over many days, with each dividend reinvested in the share on its **ex-dividend date** (the first day a
buyer no longer receives it, when the price drops by about the dividend), the daily factors multiply:

$$
1 + R_{0 \to T} = \prod_{t=1}^{T} \frac{P_t + D_t}{P_{t-1}}
$$

with $D_t$ the dividend that goes ex on day $t$ (zero on most days). For an income-paying share the gap
between the two returns is large: a 4% dividend yield is four percentage points a year that a price chart
never shows.

## Corporate actions

A **split** of $k$ for 1 gives every holder $k$ new shares for each old one, and the price divides by $k$ on
the ex-date. Nothing of value changes: the Hartwells held 4,000 shares at GBP 30.21 (GBP 120,840) on
Friday and 8,000 shares at GBP 15.16 (GBP 121,280) on Monday. A **reverse split** (1 for 10, say) does the
opposite, with $k = 0.1$.

A price history that crosses a split is two series in different units. The repair is **back-adjustment**:
divide every close *before* the ex-date by $k$, so that the whole history is in today's shares.

| Date | Close as printed (GBP) | Adjusted for the split (GBP) |
|---|---|---|
| 12 June 2026 | 30.21 | 15.105 |
| 15 June 2026 (ex-date) | 15.16 | 15.16 |

Now the overnight change is $15.16 / 15.105 - 1 = +0.36\%$, not $-49.8\%$. Dividends paid before the split
were paid on old shares, so in adjusted terms they divide by $k$ as well. In Python, adjustment is a new
dictionary built from the old one, never an edit in place:

```python
closes = {"2026-06-12": 30.21, "2026-06-15": 15.16}
adjusted = {day: (price / 2 if day < "2026-06-15" else price) for day, price in closes.items()}
```

ISO dates (`YYYY-MM-DD`) compare correctly as text, which is why the firm stores dates that way.

There is a second route that needs no adjusted series at all: on the ex-date, multiply that day's close by
$k$ inside the daily factor, $(k P_t + D_t)/P_{t-1}$. Both routes give the same answer, which makes each a
check on the other.

## Indices: many shares, one number

An **index** summarises a market. How it weights its members changes what it measures.

| Scheme | Level follows | A member's weight | What a split does |
|---|---|---|---|
| Price-weighted | the sum of prices | its price over the sum of prices | its price falls by $k$, and its weight with it; the divisor must change so the level does not jump |
| Capitalisation-weighted | the sum of market caps | $w_i = \dfrac{P_i N_i}{\sum_j P_j N_j}$ | nothing: price and share count move together |
| Equal-weighted | the average return, compounded | $1/n$, restored at each rebalance | nothing |

A price-weighted index is a historical accident: the member with the highest *price* moves it most,
whatever the size of the company. Capitalisation weighting is what most benchmarks use, and it is how a
portfolio that holds every share in proportion to its value behaves. Its weights are portfolio weights, the
`weights` you built in A-track lessons, and they always sum to one.

To keep a price-weighted index continuous across a split, the provider changes the divisor $d$ so that the
level on the ex-date, computed with the new price, equals the level computed with the old one:

$$
d_{\text{new}} = d_{\text{old}} \times \frac{\sum_i P_i^{\text{after}}}{\sum_i P_i^{\text{before}}}
$$

where both sums use the same day's prices, once with the split share's price divided by $k$.

## The caveat

Adjusted prices rewrite history. A series downloaded today differs from the same series downloaded last
year, because every new split or dividend changes every earlier number. Always know whether you hold
printed or adjusted prices. A total return assumes the dividends were reinvested: a client who took the cash
received the price return plus the cash, and that is the figure their statement should explain.
