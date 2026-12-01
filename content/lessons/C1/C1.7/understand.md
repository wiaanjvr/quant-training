## Same index, different bill

The firm's buy list has two funds that track the same index, the Vale & Harrow universe index in
`index.csv`: the Meridian World Equity Index ETF (MWEI), with an ongoing charge of 0.12% a year, and the
Meridian World Equity Index Fund (MWEF), at 0.45%. A new client's previous bank sold them a tracker on the
same kind of index at 0.90%. Camille's question is simple to ask: what does a charge of 0.10% against 0.90%
cost a client over thirty years? Answering it honestly needs four ideas: what a fund is, how its price can
drift from its value, how charges compound, and how closely a tracker actually tracks.

## What a fund is

A fund pools many investors' money into one portfolio and divides it into **units** (or shares). Its
**net asset value** per unit is

$$
\text{NAV} = \frac{\text{assets} - \text{liabilities}}{\text{units in issue}}
$$

A fund holding USD 512.6 million of shares, owing USD 1.8 million of expenses, with 8.6 million units in
issue has a NAV of USD 59.40 per unit. How investors buy and sell depends on the fund's structure. The six
funds in `funds.csv`:

| Structure | Example | How you deal | Price you get |
|---|---|---|---|
| Open-ended fund | MWEF, HAEF | with the fund, once a day | the next NAV; units are created or cancelled |
| ETF (exchange-traded fund) | MWEI, SGBE | on an exchange, all day | the market price, close to NAV |
| ETC (exchange-traded commodity) | KGLD | on an exchange, all day | the market price; a note backed by gold bullion |
| Investment trust | CPIT | on an exchange, all day | the market price, often well below NAV |

An open-ended fund has **no market price**: it deals at the next NAV it calculates, and its column in
`fund_prices.csv` is empty. C1.2 met one already: HAEF units sold on a Thursday settle three business days
later, under the fund's prospectus.

## Premiums, discounts and creation

For anything traded on an exchange, the price and the NAV are two numbers. The **premium** is

$$
p = \frac{P}{\text{NAV}} - 1
$$

and a negative premium is a **discount**. An ETF keeps $p$ small through **creation and redemption**. Large
dealers, the **authorised participants**, can deliver the underlying shares to the fund and receive new
ETF units, or hand units back and receive shares. When MWEI trades above NAV, they buy the shares, create
units and sell them, pushing the price down; below NAV they buy units and redeem them. They stop only when
the gap no longer covers their costs. Over three years MWEI's premium stayed between -0.55% and +0.53%.

An investment trust has a fixed number of shares and no creation or redemption: only buyers and sellers
set its price. Corran Property Investment Trust (CPIT) closed on 30 October 2026 at GBP 1.2710 against a
NAV of GBP 1.3793, a discount of 7.9%, and over three years its discount ranged from 5.6% to 15.3%. A buyer
pays 92 pence for a pound of property shares, and can find the discount wider when they sell.

Trading on an exchange also costs the **spread** (C1.3): you buy at the ask and sell at the bid. Dealing in
an open-ended fund at NAV avoids the spread, but you do not know the price when you place the order.

## Charges compound

The ongoing charge is accrued every day inside the NAV. No invoice ever arrives, which is why it is easy to
ignore. The firm's convention for projections: each year the portfolio grows by $g$, and then the charge
$c$ takes its share of what is there:

$$
V_n = V_0 \big( (1 + g)(1 - c) \big)^n
$$

With USD 1,000,000, thirty years and an assumed gross return of 6% a year, a 0.10% charge leaves
USD 5.57 million and a 0.90% charge USD 4.38 million. The difference, USD 1.19 million, is 21% of the
cheaper fund's result, from a charge that differs by 0.8 percentage points a year. The 6% is an assumption
chosen for the illustration, not a forecast; the gap between the two charges is what the arithmetic shows.

## Tracking difference and tracking error

The charge is what a fund says it costs. What a tracker actually costs is its **tracking difference**,
its return minus the index's return over the same period:

$$
\text{TD} = R_{\text{fund}} - R_{\text{index}}
$$

From 1 November 2023 to 30 October 2026 the index rose 13.96%, MWEI's NAV 13.34% and MWEF's 12.65%:
tracking differences of -0.61 and -1.31 percentage points. Besides the charge they include trading costs,
cash held for dealing, and the sampling of the index, so in any one period they can be larger or smaller
than the charge.

**Tracking error** measures how closely the fund follows the index from day to day: the standard deviation
of the daily differences $d_t = r_{\text{fund}, t} - r_{\text{index}, t}$, annualised with the firm's
$\sqrt{252}$. The standard library computes a sample standard deviation, dividing by $n - 1$:

```python
import math
import statistics

differences = [0.00011, -0.00008, 0.00004, -0.00013, 0.00009]
tracking_error = statistics.stdev(differences) * math.sqrt(252)   # sample, n - 1
```

| Fund | Charge | Tracking difference, 3 years | Tracking error |
|---|---|---|---|
| MWEI | 0.12% | -0.61 points | 0.20% |
| MWEF | 0.45% | -1.31 points | 0.19% |
| HAEF (active) | 1.40% | -2.85 points | 4.21% |

The two trackers follow the index almost equally closely; they differ in what they cost. The active fund
does not try to follow the index at all, so its large tracking error is by design.

## The caveat

A tracking difference is history. MWEF's three years are worth more than one, and still contain noise.
HAEF trailed the index by 2.85 points, but with a tracking error of 4.2% a year, three years cannot tell an
unlucky manager from a poor one, in either direction. The charge is the only part of a fund's cost that is
known in advance.
