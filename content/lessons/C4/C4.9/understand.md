# Momentum, quality and low volatility

Eleanor Vale built the firm on a simple philosophy: own high-quality businesses. Every client presentation says so,
and the firm runs a strategy, Vale Quality Equity, that claims to do it. Eleanor asks three questions that most firms
never ask of their own philosophy. Is quality a measurable tilt in our portfolios? What has it paid? And when has it
hurt? Answering them needs a quality factor built the way C4.8 built size and value, and two others brokers keep
proposing: momentum and low volatility.

## Three more signals

Each factor is a 2x3 sort on size and a signal, value-weighted, formed at each month end and earned over the
following month, exactly as in C4.8. Only the signal changes.

| Factor | Signal at month end $t_k$ | Long | Short |
|---|---|---|---|
| `MOM` | $P_{t_{k-1}} / P_{t_{k-12}} - 1$, in US dollars | winners (high) | losers (low) |
| `QUAL` | trailing-twelve-month net income over the latest equity | robust (high) | weak (low) |
| `LOWVOL` | standard deviation of the last 12 monthly returns | low volatility | high volatility |

`LOWVOL` is the one factor that is long the *low* end of its signal: $\tfrac12(SL + BL) - \tfrac12(SH + BH)$.

## Momentum

**Momentum** is the tendency of recent winners to keep winning. The signal skips the latest month on purpose: over a
single month, returns tend to reverse, so 12-1 momentum measures the eleven months before it. It needs only prices, and
its look-ahead risk is the timing itself: a signal dated $t$ may use closes up to $t$ and nothing later.

```python
month_end = closes.loc[month_ends(closes)]
mom = month_end.shift(1) / month_end.shift(12) - 1     # NaN until twelve month ends exist
```

In long histories of real markets, momentum has been one of the most persistent premia, and also the most violent:
its worst losses came in sharp rebounds after bear markets, when the beaten-down losers it was short rose fastest.

In the firm's simulated universe it is the other way round. Prices here revert towards fundamentals at every horizon
from one month to two years, and 12-1 momentum lost money in 47 of 57 months, about 17% a year. That is a fact about
this data, not a discovery about markets, and it carries the lesson of every factor: a premium is a property of a
market and a period.

## Quality

**Quality** has many definitions (profitability, stable earnings, low leverage). The firm uses the one closest to the
five-factor model's RMW: **profitability**, return on equity over the trailing twelve months:

$$
\text{ROE}_t = \frac{\sum_{q=0}^{3} \text{NI}_{(q)}}{\text{BE}_{(0)}}
$$

with $\text{NI}_{(0)}$ the latest known quarter's net income, $\text{NI}_{(1)}$ to $\text{NI}_{(3)}$ the three quarters
before it, and $\text{BE}_{(0)}$ the latest known quarter's book equity, which must be positive. Point in time
applies to **every** quarter in the sum: each in the version in force at the month end, all four known and non-null.
A restatement of an older quarter, which does not change which quarter is latest, does change the trailing sum once it
is published. Equity and earnings share the reporting currency, so the ratio needs no exchange rate.

## Low volatility

The CAPM's security market line says higher beta, higher expected return. In real markets the line has been
flatter than that, and low-volatility shares have earned about as much as high-volatility ones with far less risk:
the **low-volatility anomaly**. Explanations include investors who cannot borrow and so buy high-beta shares for
leverage, and a taste for lottery-like stocks. The signal is the sample standard deviation of the last 12 monthly
returns, `returns.rolling(12).std()`, which uses `ddof=1` and needs all twelve.

## How factors behave: cyclicality, crowding and crashes

An average hides the experience of holding a factor. The firm reports, for each factor:

| Measure | What it shows |
|---|---|
| annual mean, Newey-West $t$ | the premium and how precisely it is known |
| worst month | the single shock |
| worst 12 months | the worst year an investor could have lived through |
| maximum drawdown | the deepest fall from a running peak of the cumulative growth |
| share of positive months | how often it pays |

Factor returns are **cyclical**: QUAL's best twelve months here gained 12.4% and its worst lost 9.9%, around a mean of
1.6% a year. And factors can be **crowded**: when many investors hold the same long-short positions, a shock that forces
some to sell makes the long leg fall and the short leg rise together. A backtest from a quiet past says little about a
crowded future.

## Statistical and economic significance

Over 56 months, QUAL averaged 1.6% a year with a Newey-West $t$ of 0.5. That is not evidence of a premium, and even if it
were real it would be small beside its swings and beside the cost of turning over a long-short portfolio every month
(B4.5). LOWVOL earned 3.3% with $t = 1.8$; its swings were far smaller.

## Measuring a tilt

A portfolio's exposure to a factor is its loading in the regression of C4.8, with every factor the firm uses fitted
together, because the factors overlap: QUAL's correlation is about $0.61$ with SMB and $-0.60$ with HML here. A loading
can also drift. The **rolling loading**, the same regression on the 36 months ending at each month end, dated by its last
month, shows whether a tilt is a policy or an accident, and uses only data up to the date it is reported.

## The caveat

A measurable tilt is not a source of return, and a factor that has not paid is not proof that it never will. Eleanor's
quality preference can be honest without being sold as alpha: it is a choice about which risks to hold.
