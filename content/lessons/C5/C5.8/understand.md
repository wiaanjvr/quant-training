# Rebalancing

The firm's model portfolios are meant to be rebalanced at the end of every month. In practice advisers rebalance
whenever they remember. Naledi wants one policy for the firm and evidence for it: how often, and how far a portfolio may
drift before it is traded back. Base currency USD; the four models with three years of history (`cautious`, `balanced`,
`growth`, `flagship`, C4's definitions sheet), daily NAV returns from 2023-11-02 to 2026-10-30, and the firm's dealing
cost for these funds of 10 bp per unit of turnover.

## Drift

Between trades every weight drifts with its fund's return relative to the portfolio's (C4.2):
$w_i \leftarrow w_i(1 + r_i)/(1 + r_p)$. Left alone for three years, the balanced model's MWEI weight would have wandered
from 55% to 58.7% at its highest, and the largest gap between any fund and its target would have been 6.1 points.
Drift is risk the client did not choose: the portfolio stops being the mix in their mandate.

## Two kinds of policy

- **Calendar**: trade back to the targets at the close of the last business day of each month, quarter or year,
  whatever has happened.
- **Tolerance band** (threshold): at every close, compare each weight with its target; when any is more than the band
  away, trade. Either back to the **target**, or only to the **edge** of the band:

$$
\mathbf{w}^{\text{new}} = \mathbf{t} + (\hat{\mathbf{w}} - \mathbf{t})\,\frac{\text{band}}{\max_i |\hat w_i - t_i|}
$$

The edge rule scales the whole deviation back until the largest one equals the band, so the weights still sum to one.
The region inside the band is a **no-trade region**. With costs proportional to the value traded, the optimal policy
(Constantinides, 1986; Leland, 1999) has exactly this shape: do nothing inside the region, and when outside, trade only
back to its boundary. Trading further pays to undo drift that the region already tolerates. With a fixed cost per trade
the answer changes, and a jump part-way back to the target becomes worth it.

## Simulating a policy the firm's way

Policies are compared only if they are simulated by the same rules, those of the firm's reference backtest (C4's sheet,
section 8):

- the portfolio is bought at its targets at the close before the first return, a trade with turnover 1;
- a decision at the close of a day takes effect on the next row; its **turnover** is $\sum_i |w^{\text{new}}_i - w_i|$
  against the weights as they have drifted, and its cost, turnover × 10 bp, is charged against that row's return;
- each row: gross $= \sum_i w_i r_i$, net = gross − cost; then $w_i \leftarrow w_i(1 + r_i)/(1 + \text{net})$. Costs are
  paid from cash rather than from the holdings, so the weights sum to slightly more than one until the next trade;
- the band test uses each fund's share of the holdings' value, $\hat w_i = w_i / \sum_j w_j$.

Each policy is then measured, never on its return:

| Measure | Definition |
|---|---|
| cost | mean of gross − net from the second row, ×252 (the opening purchase is common to every policy) |
| tracking error | standard deviation (`ddof=1`) of gross minus the targets' return rebalanced daily at no cost, ×$\sqrt{252}$ |
| loss | cost + $\tfrac{\delta}{2}\,\text{TE}^2$, $\delta = 4$: C5.7's tracking utility prices the drift in the cost's units |

## The firm's history

For the balanced model:

| Policy | Cost (bp a year) | Tracking error | Trades | Loss |
|---|---|---|---|---|
| monthly | 2.79 | 0.23% | 35 | 0.000289 |
| quarterly | 1.56 | 0.39% | 12 | 0.000186 |
| annual | 0.69 | 0.71% | 3 | 0.000171 |
| band 2%, to target | 2.34 | 0.19% | 16 | 0.000242 |
| band 5%, to target | 1.33 | 0.43% | 4 | 0.000170 |
| band 2%, to edge | 1.10 | 0.27% | 81 | 0.000125 |
| band 5%, to edge | 0.08 | 0.47% | 6 | 0.000053 |

The edge rule trades more often than its target twin but in slivers: the 5% band traded to its edge turns over 0.008 of
the portfolio a year against 0.133. On every one of the four models the 5% band to its edge has the lowest loss (for the growth model
tied with the same band traded to target, because neither ever triggered).

## Evidence that is not one history

Those three years were one history, in which equities mostly rose. A **block bootstrap** (B4.9, C4.5) builds others
from the same days: cut the record into 21-day blocks starting anywhere, wrapping from the last day to the first, draw
blocks with replacement and join them; rows stay whole and the dates stay the same, so a monthly policy still trades at
month ends. Over 20,000 such histories the 5% band to its edge has a mean tracking error of 0.58% and a 95th percentile
of 0.74%, against 0.47% on the actual history: the history was a calm draw for this policy. Monthly rebalancing averages
0.25% at about 2.7 bp a year. The edge band still has the lowest mean loss.

## The caveat

A bootstrap can only rearrange the days it was given: a regime the three years never saw cannot appear in it, and
costs are flat here although spreads widen in a crisis (C5.7). The loss prices drift with one risk aversion, which a
client may not share. And none of this is about return: a rebalancing policy controls cost and drift, and no rule can
promise what the funds will earn.
