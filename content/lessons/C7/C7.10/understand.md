# Hedging

The Okafor Family Trust holds USD 12 million of shares that move with the firm's universe index, USD 8 million face of
the 2034 Treasury, and euros. After a difficult year, the trustees have asked to have "all the risk hedged". Eleanor
wants them shown, before anyone trades, what each hedge would remove, what it would cost every year, and what return
would be left. Every hedge in this lesson is built from a lesson before it: delta from C7.8, DV01 from C7.2, the
forward from C7.5, the put from C7.9.

## Delta hedging, and why it is never perfect

The bank that sells the Goldfarbs their index put does not keep the risk. It buys delta of the index for every put it
sold (a put's delta is negative, so the hedge is a short), and adjusts the holding as the index moves. Black-Scholes
(C7.7) says that, rebalanced continuously, this hedge turns the premium received into exactly the payoff owed. Real
hedges are rebalanced at intervals, and the **hedging error** is what is left at expiry: the premium, the gains and losses
of the hedge and its interest, less the payoff.

On 2,000 simulated paths of the index, with the option priced and hedged at the volatility the paths really have
(26.59%, a one-year at-the-money call, 252 steps), the error's standard deviation as a share of the premium is:

| Rebalanced | every day | every week | every month |
|---|---|---|---|
| standard deviation of the error | 4.8% | 10.4% | 21.0% |

Its mean is close to zero: the price is right on average. Its spread falls roughly like one over the square root of
the number of rebalancings, so going from monthly to daily, 21 times as many trades, cuts it about $\sqrt{21} \approx 4.6$
times. Every rebalancing costs a spread, so the bank chooses between error and cost.

## When volatility is not what was paid for

Over a short step the hedged position gains or loses, to first order,

$$
\tfrac{1}{2}\,\Gamma\, S^2 \left(\sigma_{\text{realised}}^2 - \sigma_{\text{implied}}^2\right) \Delta t
$$

for a seller of the option: the seller is short gamma (C7.8), and loses when the share moves more than the price assumed.
Two of the firm's alternative histories (`v1/environments`) show it. A one-year 90% put on the index, sold and hedged daily
at last year's 21.90%, earned its seller 76% of the premium on the first year of `calm_bull`, where the index's realised
volatility was 9.4%, and lost 16% of it on `high_volatility`, where realised volatility was 25.1%. Rebalanced weekly
instead, the second loss was 78% of the premium: on one path, frequency changes the answer by luck as well as by size. An
option's price is a bet on volatility that a hedge cannot remove.

## Hedging interest rate risk with duration

A bond position's sensitivity to a parallel move is its DV01 (C7.2). Selling another bond whose DV01 matches removes it:

$$
\text{face to sell} = 100 \times \frac{\text{DV01 of the position}}{\text{DV01 per 100 of the hedge}}
$$

The Okafors' 2034 Treasury has a DV01 of 0.0641 per 100, USD 5,129 a basis point on USD 8 million face. Hedged with the
2029 Treasury (0.0234 per 100) it takes USD 21.9 million face; with the 2056 Treasury (0.1707 per 100) USD 3.0 million.
Both remove the parallel risk exactly, to first order. Neither removes a change in the curve's shape: if two-year yields
rise more than ten-year ones, as they did in the firm's rate-shock history, each hedge leaves a different loss or gain.
A DV01 hedge is a hedge against one scenario, a parallel shift.

## What a hedge costs every year

| Hedge | Removes | Costs, per year |
|---|---|---|
| a one-year 90% index put | falls beyond 10% over the year | the premium: 6.00% of the position at today's prices |
| selling futures or a delta hedge | almost all equity exposure, up and down | the equity return given up, plus trading |
| a DV01 hedge | parallel moves in yields | the yield difference between the bond held and the bond sold |
| selling euros forward (C7.5) | the euro's moves against the dollar | the interest differential, which can be a gain, not a fee |

A protective put is insurance: at 6.00% a year, the index must fall almost 16% over the year before the put has paid for
itself. A currency forward has no premium; the forward points are the difference between two deposit rates, not an
expected loss. And a family that hedges equity, rates and currency all at once owns, economically, a dollar deposit: its
expected return is the dollar cash rate, less every cost of getting there. "All the risk hedged" is a description of
cash.

## The caveat

A hedge removes a named risk at a stated cost, and nothing else. Each leaves something: the error between rebalancings,
the volatility actually realised, the shape of the curve, the bank's ability to pay. None of this is a reason not to
hedge. It is the reason to say, for each hedge, what it removes, what it costs, and what it leaves behind.
