# Implied volatility

Every October the Goldfarb Family Office buys one year of protection on its equity portfolio: a put on the firm's
universe index, struck 10% below the index, written over the counter by its bank. On 30 October 2025, with the index at
1,211.80, the 1,091 put cost 36.35 points, 3.00% of the position. Today, 30 October 2026, with the index at 1,139.57,
the 1,026 put costs 68.37 points: 6.00%. Eleanor's question is not whether the bank is greedy. It is what the market now
believes that it did not believe a year ago. Black-Scholes, run backwards, answers it.

## Running the model backwards

C7.7 took a volatility and gave a price. Every other input to the formula is on a screen or in the contract: spot, strike,
time, the zero rate, income. So a quoted price fixes the one remaining number: the **implied volatility**, the $\sigma$ at
which the formula reproduces the market's price.

$$
\text{BS}(\sigma_{\text{imp}}) = P_{\text{market}}
$$

There is no formula for $\sigma_{\text{imp}}$, but the problem is well made for root finding (A3.11): the price rises
steadily with volatility, because vega (C7.8) is positive, so there is exactly one answer when there is one at all.

- **Newton's method** uses vega as the slope: $\sigma_{n+1} = \sigma_n - (\text{BS}(\sigma_n) - P)/\nu(\sigma_n)$. For
  today's 90% put, started at 20%, the guesses are 31.44%, 30.553%, 30.55058% and 30.550575%: fast near the answer. Far
  out of the money vega is tiny, and a step can be thrown far away, as C7.1 found for yields.
- **A bracket** is safer. At $\sigma = 10^{-6}$ the price is almost the discounted intrinsic value; at $\sigma = 5$ it is
  almost its upper bound. `scipy.optimize.brentq` between the two always converges, and is what the firm uses.

## Prices that have no volatility

A bracket needs a sign change, and some prices have none. No model can produce an option price outside its
**no-arbitrage bounds**:

| Option | Lower bound | Upper bound |
|---|---|---|
| call | $\max(S e^{-qT} - K e^{-rT}, 0)$ | $S e^{-qT}$ |
| put | $\max(K e^{-rT} - S e^{-qT}, 0)$ | $K e^{-rT}$ |

A call can never be worth more than the share, nor less than a forward struck at $K$ (C7.6). A price on or beyond a bound
is a typing error, a stale quote or an arbitrage, and the solver must refuse it with a clear error rather than return the
edge of its bracket as if it were an answer. That guard is the first unit test (A3.8) an implied-volatility function
needs; the second is the round trip: price at a volatility, solve, and get the volatility back.

## The smile

Solve every strike on the bank's sheet and plot the implied volatilities against the strike. Black-Scholes says the line
should be flat: one share, one volatility. It is not.

| Strike, % of index | 70 | 80 | 90 | 100 | 110 | 120 | 130 |
|---|---|---|---|---|---|---|---|
| 30 October 2025 | 29.6% | 25.4% | 21.9% | 19.1% | 16.7% | 14.7% | 13.0% |
| 30 October 2026 | 41.3% | 35.4% | 30.6% | 26.6% | 23.3% | 20.5% | 18.2% |

The curve slopes down from left to right: this is the **skew**, the equity form of the volatility smile. Out-of-the-money
puts cost more than Black-Scholes at the at-the-money volatility would charge. The market is saying what B3.4 found in the
firm's own data: large falls are far more likely than a lognormal with one volatility allows, volatility itself jumps when
prices fall, and investors pay heavily for insurance against crashes.

So the doubled premium has two parts. Today's 90% put, priced at last year's 90% volatility of 21.9%, would cost 3.24% of
the index, not 3.00%: rates and the index level explain almost nothing. The rest is volatility. The whole curve has risen,
by five points at the highest strike and twelve at the lowest, and the skew has steepened, the 90% strike now 7.3 points above the 110% against 5.2 last year.
The market now charges a higher price for the index's uncertainty, and a still higher one for a fall.

## Implied is not realised

The index's realised volatility over the past year was 18.3%, against 26.6% implied at the money. Implied volatility has
sat above realised in both years. Part of the gap is a forecast that the next year will be rougher; part is a risk premium
that buyers of protection pay to sellers, who bear the losses in a crash. Implied volatility is a price, not a forecast,
and nobody can split it cleanly into the two parts.

## The caveat

An implied volatility is only as good as the price it came from: one cent on a far out-of-the-money put moves it by a
few thousandths of a point, a stale quote by whole points. Black-Scholes is used here as a **quotation device**, a way to
compare prices across strikes and dates, not as a description of how the index moves; the smile is precisely the evidence
that it does not. And a market that charges 6% for protection is not predicting a 10% fall. It is charging for the chance
of one, and for bearing it.
