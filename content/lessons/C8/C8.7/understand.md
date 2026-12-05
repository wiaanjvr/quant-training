# Transaction costs and slippage

C8.4 found that what the founder signal knows is mostly the market's reversal and value effect in disguise. Tobias's
next step was the obvious one: trade those directly. His **value-and-reversal portfolio** holds, each month, the fifth
of companies that are cheapest on book-to-market and fell most over the month just ended (C8.4's z-scores of
$\ln(\text{bm})$ and of minus last month's return, added). Run through C8.6's engine, gross of costs, it beat the
equally weighted universe by 4.0% a year from July 2021 to October 2026, with a $t$ of 2.35. It also turns over 1.22 of
its value a month, replacing about three fifths of its holdings, and it holds smaller companies than the universe (a
median of USD 1.19 billion against 1.85 billion). Naledi's question: what is left after trading?

Two warnings come first. The portfolio was designed after C8.4's results were seen, so its gross edge is exploratory,
not a confirmed finding (C8.11 counts the cost of that). And in this simulated market prices revert towards
fundamentals by construction, so value and reversal work here; that is a property of this data, not of real markets.

## What a trade costs

Three costs are paid on every trade (C1.3):

| Cost | Where it comes from | Grows with size? |
|---|---|---|
| commission | the broker's fee | no |
| half the spread | buying at the offer or selling at the bid, half the quoted spread away from the mid | no |
| market impact | taking liquidity: the order walks the book and the price moves against it | yes |

The firm's convention prices a trade of $Q$ (USD millions) in a company whose average daily value traded is ADV, with
daily volatility $\sigma_d$, at

$$
c = \text{commission} + \tfrac12\,\text{spread} + 10^4\,Y\,\sigma_d\sqrt{\frac{Q}{\text{ADV}}} \quad \text{bps of the value traded}
$$

with a commission of 3 bps and $Y = 0.5$. The square root is the **square-root impact law**: impact grows with the
square root of the trade's share of a day's volume, so doubling an order raises its impact per unit by about 41% and
its total impact cost 2.8 times. It is an empirical regularity of real markets, and the coefficient is the firm's assumption,
not a measurement. The screening data has no trades or quotes, so the dealing desk estimates liquidity from what was
known each month: ADV is half of one per cent of the company's value a day, and the spread is wider for smaller and
more volatile companies (`liquidity.parquet`; c8_definitions.md section 10).

```python
cost_bps = 3.0 + spread_bps / 2 + 1e4 * 0.5 * daily_vol * np.sqrt(trade_usd_m / adv_usd_m)
```

## From trades to a net return

C8.6's engine records every trade: the target minus the drifted weight. At a portfolio size $A$, a trade of
$|\Delta w_i|$ is $Q_i = |\Delta w_i| A$, and the month's cost, as a fraction of the portfolio, is
$\sum_i |\Delta w_i|\, c_i / 10^4$, priced with the liquidity of the month the trade was decided. The net return is the
gross return minus that cost. Costs do not feed back into the next month's weights in this convention; with a flat
rate inside the engine they do, so the two differ slightly.

## Break-even cost and turnover

Before any model, one division says how much room there is. With a gross active return $G$ a year and annual turnover
$T$ (mean monthly turnover times 12), the **break-even cost** is $G / T$: the cost per unit traded at which nothing is
left. The value-and-reversal portfolio has $G = 4.0\%$ and $T = 14.6$, so it breaks even at **27.4 bps** per unit traded.
Read the other way, at a given cost per unit $c$, the **break-even turnover** is $G / c$.

## Slippage and capacity

**Slippage** is the gap between the paper return and the return a real portfolio gets: the costs above, paid because
trading moves prices. It depends on size. At USD 10 million the value-and-reversal portfolio pays about 21 bps per unit
traded, 3.1% a year; at USD 100 million, 41 bps and 6.0% a year, more than its gross edge. The commission and half
spreads cost 1.75% a year at any size; the impact is the part that grows.

Because impact grows with $\sqrt{A}$, the net active return falls as the portfolio grows:

$$
\text{net}(A) = G - F - k\sqrt{A}
$$

with $F$ the fixed costs a year and $k\sqrt A$ the impact a year. **Capacity** is the size at which nothing is left,
$A^* = \big((G - F)/k\big)^2$. A strategy with a fine gross edge can have almost no capacity, and a strategy with a
tiny edge and low turnover can have more than it.

## The caveat

Every number here rests on assumed costs. The square-root law is a good description of large samples of real trades
and a poor guarantee for any one of them; spreads and volumes in a crisis are not those of a normal month (the
liquidity crisis in `v1/environments` has spreads nearly five times normal and volumes less than half). A backtest net
of modelled costs is still a backtest: better than a gross one, and still not a forecast.
