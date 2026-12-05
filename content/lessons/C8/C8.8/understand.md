# Momentum and mean reversion strategies

Eleanor distrusts momentum on principle: buying what has gone up is the opposite of buying value. Naledi wants the
evidence laid out instead of the principle. The firm has two markets to look at, and they disagree, which is the most
useful thing about them.

## Two kinds of momentum

**Cross-sectional momentum** ranks assets against each other on their past return and holds the winners against the
losers. C4.9's `MOM` factor is one: the 12-1 return (eleven months, skipping the latest) sorted into portfolios. It is
**market-neutral by construction**: it bets on the ordering, not the level.

**Time-series momentum** asks each asset about itself: hold it long if its own past return is positive, short (or out)
if negative. A portfolio of such bets is long the market after it rose and short after it fell, so it carries a
market-timing bet that cross-sectional momentum does not.

| | Cross-sectional | Time-series |
|---|---|---|
| signal | rank of past return among the assets | sign of each asset's own past return |
| net exposure | about zero | follows the market's past direction |
| wins when | past winners keep beating past losers | trends persist in each asset |

Skipping the most recent month is deliberate: over one month, returns tend to **reverse**, and the reversal would
contaminate a slower trend signal.

## Mean reversion and its half-life

The opposite of momentum is **mean reversion**: a deviation from some level shrinks over time. C8.5's AR(1),
$x_t = c + \phi\, x_{t-1} + \varepsilon_t$, measures how fast. With $0 < \phi < 1$ a deviation decays by a factor $\phi$
each period, and its **half-life** is

$$
h = \frac{\ln 0.5}{\ln \phi}
$$

periods. A negative autocorrelation of returns (C8.5) is the same phenomenon seen in returns: what went up comes down.

## The screening universe reverts by construction

`v1/screening`'s prices are fair value times a sentiment term that decays back towards it (its manifest says so). On
that market:

- the 12-1 momentum quintile spread (top fifth minus bottom fifth, equal weights) **lost 15.5% a year** from February
  2022 to October 2026, $t = -5.0$, negative in 44 of 57 months, and lost half its value;
- the one-month reversal (last month's losers minus its winners; one month is the shortest horizon month-end data can
  see) **earned 8.7% a year**, $t = 3.9$, but it turns over 3.3 of its value a month on its two sides, so it breaks even
  at about 22 bps per unit traded (C8.7);
- the cheapness of a company, its log book-to-market measured against its own average, decays with $\hat\phi = 0.954$
  a month: a half-life of about **15 months**.

That is the market's construction showing through, not a discovery, and not evidence about real markets, where
published results on momentum and reversal differ by period and by market.

## The sixty shares: a result that does not travel

The 60-share market was simulated with no momentum or reversal mechanism at all. There, a cross-sectional 6-1 momentum
portfolio (the top twelve minus the bottom twelve by their return over five months, skipping the latest, rebalanced
monthly in US dollars) earned **16.5% a year**, $t = 2.0$, over 29 months. Before believing it, count the tries: 3-1
momentum lost 2.8% a year and 12-1 earned 6.7% ($t = 0.85$). Then run the same rule on the six alternative histories
in `v1/environments`, built from the same companies with no momentum either: it ranges from $-8.1\%$ to $+16.4\%$ a year,
negative in four of six. A $t$ of 2 from one path of 29 months, picked from three lookbacks, is what luck looks like.

## Momentum crashes

Momentum's worst losses are not random. After the market has fallen, the losers are the shares that fell most, which
are typically the **high-beta** ones; the winners are the defensive ones. So after a fall a winners-minus-losers
portfolio is **short the market**, and when the market rebounds sharply it loses heavily, all at once: a **momentum
crash**. Published studies of real markets find the worst momentum months clustered in such rebounds.

You can see the mechanism in the sixty shares without any crash. Measure each share's beta over the 126 days before
each month end; the winners' average beta minus the losers' moves with the market's past six months, with a
correlation of 0.66. After the market fell it was negative, after it rose positive. The exposure was there; in these
29 months the rebound that would have punished it did not come at the wrong time.

## The caveat

Every number here is a property of one simulated market or another. The screening market was built to revert, so
reversal works there by design; the sixty shares were built without either effect, so any momentum found there is
noise. Real markets were built by nobody, which is why the firm asks the same question of every result: does it
survive a different period, a different market and an honest count of the tries?
