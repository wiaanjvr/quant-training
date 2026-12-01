## A sale the market cannot swallow

The Nakamura Family Trust holds 39,700 shares of Kestrel Capital (KSC), worth USD 6,546,530 at Friday's
close of 164.90. The family wants the cash, and Eleanor's question is blunt: if the firm pushes the whole
holding through the order book today, what will it actually fetch? The closing price multiplied by the
share count is the answer only for a holding small enough that selling it changes nothing. To see why this
one is not, you need the order book.

## The limit order book

An exchange keeps every unexecuted limit order in a **limit order book**. Orders to buy are **bids**,
best (highest) first; orders to sell are **asks**, best (lowest) first. Each price is a **level**, with the
total quantity waiting there. Kestrel's book at 15:00 on 30 October, top five levels:

| Bid quantity | Bid (USD) | Ask (USD) | Ask quantity |
|---|---|---|---|
| 120 | 164.80 | 165.00 | 100 |
| 150 | 164.65 | 165.15 | 160 |
| 200 | 164.50 | 165.30 | 200 |
| 180 | 164.30 | 165.50 | 150 |
| 250 | 164.10 | 165.70 | 260 |

A market sell order executes against the best bid first. When that level is used up it moves to the next,
and the next: it **walks the book**. A market buy walks the asks upwards. A limit order walks only as far as
its limit price, and whatever is left waits in the book (C1.2).

## Spread and mid

$$
m = \frac{b + a}{2}, \qquad \text{spread}_{\text{bps}} = \frac{a - b}{m} \times 10{,}000
$$

where $b$ is the best bid, $a$ the best ask and $m$ the **mid**. For Kestrel, $m = 164.90$ and the spread of
0.20 is 12.1 basis points. Nobody trades at the mid: it is the reference price, halfway between what you can
sell for and what you can buy for. A small market order pays about half the spread against the mid; buying
and selling straight back again (a round trip) pays all of it.

Prices move in **ticks**, here USD 0.01, so the spread is 20 ticks. Python disagrees until you ask it
properly:

```python
print((165.00 - 164.80) / 0.01)          # 19.999999999998863
print(int((165.00 - 164.80) / 0.01))     # 19: int() truncates
print(round((165.00 - 164.80) / 0.01))   # 20
```

Neither 164.80 nor 0.01 is exact in binary (A1.1). When a result must be a whole number of ticks, round it;
never truncate it.

## Walking the book

The price a large order achieves is the **volume-weighted average** of the levels it consumes:

$$
\bar{p} = \frac{\sum_i p_i \, q_i}{\sum_i q_i}
$$

where $q_i$ is the quantity taken at level $i$, all of each level until the last, which is taken only in
part. Selling 500 Kestrel shares takes 120 at 164.80, 150 at 164.65, 200 at 164.50 and the last 30 at
164.30, for an average of 164.605. The **shortfall** against the mid is

$$
\frac{m - \bar{p}}{m} \times 10{,}000 = \frac{164.90 - 164.605}{164.90} \times 10{,}000 = 17.9 \text{ bps}
$$

Twice the size costs more than twice as much: 1,000 shares average 164.3625, a shortfall of 32.6 bps. All
ten visible bid levels hold 2,450 shares, and selling them all costs 77.8 bps. The Nakamuras own sixteen
times that.

## Liquidity: depth, volume and participation

**Depth** is the quantity displayed near the mid. It is a photograph: orders arrive and are cancelled all
day, so the book refills, at a price. A better guide to how much can be sold is **average daily volume**
(ADV): the mean number of shares traded per day over a recent window, here the last 20 business days. Kestrel
trades 4,389 shares on an average day.

The **participation rate** is the order's size as a share of ADV. The Nakamuras' holding is 39,700 / 4,389 =
9.0 days of the entire market's trading. Desks usually cap participation, here at 20% of ADV per day, to
avoid becoming the whole market; at that pace the sale takes $\lceil 39{,}700 / (0.2 \times 4{,}389) \rceil = 46$
business days. `math.ceil` rounds up, because a partial day is still a day.

## Market impact: a model, stated as one

What happens beyond the visible book can only be estimated. A widely used rule of thumb is the
**square-root model**:

$$
\text{impact} \approx Y \, \sigma \sqrt{\frac{Q}{V}}
$$

where $\sigma$ is the share's daily volatility (a decimal), $Q$ the order size, $V$ the ADV, and $Y$ a
coefficient fitted to large samples of institutional trades, of order one. The firm uses $Y = 1.0$, and
Ingrid's risk system gives Kestrel's daily volatility as 0.022. For the whole holding in one day:
$1.0 \times 0.022 \times \sqrt{9.04} = 0.066$, about 660 bps, or roughly USD 430,000.

Treat that as a model's answer, not a fact. The model was fitted on trades that were a modest fraction of a
day's volume; nine days' volume in one day is far outside that evidence, and the true cost could be much
larger. Its use is to compare plans on the same footing: under the same model, a sale at 20% participation
costs $0.022 \times \sqrt{0.2} = 0.98\%$ per day's slice.

## Explicit and implicit costs

| Cost | Kind | Example |
|---|---|---|
| Commission | explicit: on the invoice | 10 bps of the value traded, with a minimum per order |
| Taxes | explicit | 0.5% stamp duty on purchases of UK shares; none on sales |
| Spread | implicit: in the price | half the spread against the mid for a small order |
| Market impact | implicit | the walk through the book, and the price moving away |
| Delay | implicit | the price moving while the order waits or goes unfilled |

Explicit costs are easy to see and usually the smaller part. Implicit costs never appear on a statement,
which is why they are measured as a shortfall against the mid at the moment of decision.

## The caveat

A book snapshot shows only what is displayed at one moment, on one venue. Some orders are hidden, and
buyers who see a large seller step back. A cost computed from the snapshot is exact about the photograph and
uncertain about the trade. Selling slowly cuts impact but leaves the family exposed to Kestrel's price for
weeks: at 2.2% a day, a 46-day sale is a large bet of its own. Choosing between the two is a judgement for
Eleanor and the family; your numbers make the trade-off visible, not the decision.
