# Portfolio weights and portfolio returns

The firm's `balanced` model portfolio holds three USD funds: 55% MWEI (world equities), 35% SGBE (government bonds)
and 10% KGLD (gold), rebalanced to those targets at the close of the last business day of each month. For a
euro-based client such as the Marchetti Family Office it returned **6.1%** over the last year (2025-10-30 to
2026-10-30, net of fund charges, gross of the firm's fee). The client report beside it showed each fund's
contribution, and the contributions added up to 6.4%. Naledi wants to know which funds earned the 6.1%, and why
the report cannot add up its own numbers.

## A portfolio's return is a weighted sum

On one day, a portfolio's simple return is the weighted sum of its holdings' simple returns, with the weights
**at the start of the day** (the previous close):

$$
r_{p,t} = \sum_{i=1}^{n} w_{i,t-1}\, r_{i,t} = \mathbf{w}_{t-1}^\top \mathbf{r}_t
$$

On 31 October 2025, at the targets, MWEI lost 0.417% in euros, SGBE gained 0.440% and KGLD lost 0.944%, so
$r_p = 0.55(-0.00417) + 0.35(0.00440) + 0.10(-0.00944) = -0.00170$. It is exact, because each holding's money
grows by its own return and the portfolio is the sum of the holdings' money. It is a sum of **simple** returns
(C4.1): weighting log returns gives a number the portfolio never earned.

B1.1 wrote a day's return for many portfolios as one matrix product. With $\mathbf{R}$ the $T \times n$ matrix of daily
returns and $\mathbf{W}$ an $n \times k$ matrix of weights, `R @ W` is $T \times k$. That shortcut silently assumes the
weights are the **same every morning**, which is true only for a portfolio rebalanced every day.

## Weights drift

A holding that beats the rest grows as a share of the portfolio. Between rebalances, each weight moves with its
own return relative to the portfolio's:

$$
w_{i,t} = w_{i,t-1}\,\frac{1 + r_{i,t}}{1 + r_{p,t}}
$$

The new weights still sum to one. On a rebalance date the firm resets them to the targets at that day's close,
after the day's return has been earned at the drifted weights; the reset weights earn the next day's returns.

```python
w = targets.to_numpy(dtype=float)
for date, r in zip(returns.index, returns.to_numpy()):
    r_p = w @ r                        # today's return, at this morning's weights
    w = w * (1 + r) / (1 + r_p)        # tonight's drifted weights
    if date in rebalance_dates:
        w = targets.to_numpy(dtype=float)
```

Over the year, the balanced model's MWEI weight drifted between 52.4% and 56.8% around its 55% target. Three
assumptions give three different returns from the same funds and the same targets:

| Rebalancing | Return over the year, EUR |
|---|---|
| every day (`R @ w`) | 6.39% |
| monthly (the firm's rule) | 6.08% |
| never (buy and hold from the start) | 5.88% |

None is a mistake; using one while the client's portfolio does another is.

## Contributions that add up

On one day, holding $i$ contributes $w_{i,t-1} r_{i,t}$, and the contributions add up to $r_{p,t}$ exactly. Over a
year they do not, if they are simply summed: $\sum_t r_{p,t}$ is not the compound return
$\prod_t (1 + r_{p,t}) - 1$. That is the client report's 6.4%. The other tempting shortcut, each fund's target weight
times its return for the year, gives 5.88%, the buy-and-hold figure, because it ignores the monthly rebalancing.

The firm's definition counts money. Holding $i$'s gain on day $t$ is $w_{i,t-1} r_{i,t}$ times the portfolio's value
that morning, and the portfolio's value relative to the start is $\prod_{s < t} (1 + r_{p,s})$. So

$$
c_i = \sum_{t=1}^{n} w_{i,t-1}\, r_{i,t} \prod_{s=1}^{t-1} (1 + r_{p,s}),
\qquad \sum_i c_i = \prod_{t=1}^{n} (1 + r_{p,t}) - 1
$$

each holding's gain in euros over the starting value. The sum is exact, because it is the change in value split by
where the money was made. For the balanced model in euros:

| Fund | Return for the year, EUR | Contribution |
|---|---|---|
| MWEI | 0.34% | 0.58 points |
| SGBE | 14.48% | 4.74 points |
| KGLD | 6.24% | 0.76 points |
| Portfolio | | **6.08%** |

The bond fund, a third of the money, earned three quarters of the return. Other linking methods exist (they share
the compounding cross-terms out differently) and any of them adds up; the firm uses this one because each figure
is a sum of money a client can recognise.

## Whose currency?

Every fund here is priced in dollars. A euro investor's return on a dollar asset compounds the asset's own return
with the dollar's move against the euro (C1.6):

$$
1 + r^{\text{EUR}}_t = (1 + r^{\text{USD}}_t)\,\frac{S_t}{S_{t-1}}, \qquad S_t = \frac{1}{\text{usd\_per\_unit}_{\text{EUR},t}}
$$

with $S_t$ the euros paid for one dollar. `fx_rates.csv` quotes dollars per unit of each currency, so the euro price
of a dollar is its reciprocal; for a holding in a third currency, the cross rate is the ratio of the two
`usd_per_unit` columns. Over the year the dollar rose 7.0% against the euro (0.8756 to 0.9366 euros). In dollars the
balanced model **lost** 0.83%; in euros it gained 6.08%. Splitting each contribution into the part the fund's own
return earned and the part the currency added, the funds' dollar returns contributed $-0.60$ points and the dollar
6.67. The euro client's good year was almost entirely a currency year, which the report should say, because the
dollar can fall as easily.

## The caveat

Contributions explain where last year's return came from. They are not a ranking of which fund to buy: SGBE's 4.74
points came from a year in which bond yields fell and the dollar rose against the euro, and neither repeats on demand.
A contribution table is an audit of the past, and a client report must not let it read as a forecast.
