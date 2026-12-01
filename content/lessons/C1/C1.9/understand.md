## Fourteen per cent, and hardly a wobble

In 2018 the Montague Settlement committed GBP 10 million to Kingsbridge Growth Partners III, a private
equity fund (fictional, like every fund in this course). Over the eleven quarters to September 2026 the
manager's reports show a return of 14.4% a year and not one losing quarter, while listed shares fell 17% in
the first three months of 2024. The trustees would like to commit more. Eleanor suspects that the
smoothness says more about how the fund is priced than about how safe it is. To judge, you need to know how
private assets return money, how their returns are measured, and why their prices are not market prices.

## Alternatives in a family portfolio

| Asset | What it is | How you get out | How it is valued |
|---|---|---|---|
| Private equity | a fund that buys companies and sells them four to seven years later | when the fund sells; or a secondary sale at a discount | the manager's estimate, quarterly, weeks late |
| Hedge fund | a pooled fund trading listed markets, often with leverage | monthly or quarterly, after notice, subject to gates | from market prices, mostly |
| Real assets | property, infrastructure, farmland | sale of the asset, or a fund's redemption queue | independent appraisals, a few times a year |

Families hold them hoping for returns that listed markets do not offer, a premium for tying money up, and
diversification. They pay for that in fees, in **illiquidity** (money that cannot be had back when it is
wanted) and in prices that are estimates.

## Commitments, calls and distributions

A private equity investor **commits** an amount. The manager draws it down in **capital calls** over the
first four or five years, as it buys companies and charges fees, and pays **distributions** as it sells
them. In between, the investor's stake is the manager's **NAV**: an estimate. Money not yet called, the
**unfunded commitment**, must be available at a few days' notice, which is a liquidity need of its own.

Three multiples summarise the position, with $PI$ the capital paid in and $D$ the distributions:

$$
\text{DPI} = \frac{D}{PI}, \qquad \text{RVPI} = \frac{\text{NAV}}{PI}, \qquad \text{TVPI} = \frac{D + \text{NAV}}{PI}
$$

At the end of 2025 the Montague stake had paid in GBP 9.5 million, received GBP 10.5 million and was valued
at GBP 5.23 million: a DPI of 1.11 (more than its money back in cash) and a TVPI of 1.66. A multiple of
invested capital ignores time: 1.66 in three years and 1.66 in fifteen are very different investments.

## IRR: bisection again

The **internal rate of return** is the annual rate at which the cash flows are worth nothing net:

$$
\text{NPV}(r) = \sum_{t=0}^{T} \frac{CF_t}{(1 + r)^{t}} = 0
$$

where $CF_t$ is the net cash flow in year $t$ (distributions less calls), with each year's flows treated as
at its end, the firm's convention, and the NAV added to the last year's flow as if the stake were sold
then. When the net flows change sign once, from money paid in to money received, the NPV is above zero at
every rate below the IRR and below zero at every rate above it, so C1.5's bisection finds the root: bracket
it, then halve.

```python
def npv(rate, flows):
    return sum(flow / (1 + rate) ** t for t, flow in enumerate(flows))
```

Start from a low rate of -0.99 and a high rate of 10. If NPV at the midpoint is above zero the rate must be
higher, so the midpoint becomes the new low end; otherwise it becomes the new high end. If the two ends
give NPVs of the same sign, there is no root in the bracket: say so with an error rather than return a
number. For Kingsbridge the answer is 13.2% a year from 2018 to 2025.

## The J-curve

| Year end | Paid in (GBP m) | Distributed | NAV | Cumulative net cash | TVPI | IRR to date |
|---|---|---|---|---|---|---|
| 2018 | 2.5 | 0.0 | 2.15 | -2.5 | 0.860 | |
| 2019 | 4.5 | 0.0 | 4.40 | -4.5 | 0.978 | -4.0% |
| 2021 | 8.0 | 1.4 | 8.80 | -6.6 | 1.275 | 15.0% |
| 2025 | 9.5 | 10.5 | 5.23 | +1.0 | 1.656 | 13.2% |

Early on, fees are charged on the whole commitment and companies are held at cost, so the interim IRR is
negative: the dip of the **J-curve**. The cumulative cash position is lowest in 2021, at GBP 6.6 million
out, and turns positive only in 2025, seven years after the first call.

## Hedge fund fees

The classic hedge fund charges "2 and 20": a **management fee** of 2% of assets and a **performance fee**
of 20% of gains, but only above a **high-water mark**, the highest value on which a performance fee has
been paid. The firm's convention for one year: the management fee is $m \times \text{NAV}_{\text{start}}$,
taken at the year end; the value before the performance fee is
$V = \text{NAV}_{\text{start}}(1 + g) - m \times \text{NAV}_{\text{start}}$; the performance fee is $p \times \max(V - \text{HWM}, 0)$; and the mark becomes the larger
of itself and the year-end NAV. A fund of GBP 1,000,000 that makes +12%, -10% and +15% gross pays
performance fees of GBP 20,000, 0 and 0: in the third year it is still below the mark set in the first.

## Illiquidity and stale prices

A private asset has no daily price. Its NAV comes from appraisals that lean on the last valuation, so the
reported return $r^*_t$ is a blend of the true return $r_t$ and the last report:

$$
r^*_t = \alpha \, r_t + (1 - \alpha) \, r^*_{t-1}
$$

With $\alpha$ small, most of each quarter's news is held back and spread over later quarters. The reported
series is smooth, its volatility understated and its link to listed markets hidden. Rearranged, the same
equation **unsmooths** it:

$$
r_t = \frac{r^*_t - (1 - \alpha) \, r^*_{t-1}}{\alpha}
$$

Quarterly volatility is annualised with $\sqrt{4}$, because a year has four quarters. The firm's
$\sqrt{252}$ applies to daily returns only.

## The caveat

An IRR that includes a NAV includes the manager's estimate, unsold. Unsmoothing is a model too: $\alpha$
is itself estimated, and a different $\alpha$ gives a different answer. What neither can do is make risk
disappear. An asset that is not marked to market still has a market value; it simply has not been asked.
