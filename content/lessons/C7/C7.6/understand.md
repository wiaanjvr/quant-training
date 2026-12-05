# Options: calls, puts and payoffs

Isobel Penrose founded Halcyon Data and still runs it. She holds 1,500,000 of its shares, worth EUR 57,105,000 at
Monday's close of 38.07 on 10 August 2026. The shares have more than tripled since June 2024 and fallen a fifth since
June, and when Halcyon raised money this summer she agreed not to sell any of them before 10 August 2028. The board
has cleared a hedge that sells nothing. Her bank offers one: a **zero-cost collar**. She buys two-year puts struck at
EUR 32, sells two-year calls struck at EUR 48, and pays no premium. Eleanor wants its payoff understood before anyone
signs. This lesson builds
positions from C1.8's payoffs, finds the relation every option price must respect, and reads the strategies on offer.

## Calls and puts

A **European call** gives its holder the right, not the obligation, to buy the underlying at the **strike** $K$ on the
**expiry** date; a **put** gives the right to sell. The buyer pays a **premium** today; the seller (the **writer**)
receives it and takes on the obligation. At expiry, with $S_T$ the share price then,

$$
\text{call} = \max(S_T - K, 0), \qquad \text{put} = \max(K - S_T, 0)
$$

A short position's payoff is the negative of the long one. **Profit** is payoff less premium; this lesson ignores the
interest the premium could have earned, which over two years at 2.5% is worth noting and C7.7 puts back. Written
with NumPy, a payoff takes a whole array of possible prices at once (A3), which is what a diagram needs:

```python
import numpy as np

prices = np.linspace(0, 80, 161)          # possible prices at expiry, EUR
put = np.maximum(32 - prices, 0.0)        # a long put struck at 32
call = np.maximum(prices - 48, 0.0)       # a long call struck at 48
```

`np.maximum` compares element by element; Python's `max` would fail on an array.

## Positions add

A position's value at expiry is the sum of its legs, each payoff times its quantity, negative for a short leg. Per
share, Isobel's collar is

$$
V(S_T) = S_T + \max(32 - S_T, 0) - \max(S_T - 48, 0)
$$

Below 32 the put pays exactly what the shares lose, so $V$ stays at 32; above 48 the short call takes everything
the shares gain, so $V$ stays at 48; in between she holds the shares as before. A dict of small functions, as in
C1.8, keeps any position in one place:

```python
PAYOFFS = {"call": lambda s, k: np.maximum(s - k, 0.0), "put": lambda s, k: np.maximum(k - s, 0.0)}
legs = [("put", 32.0, 1), ("call", 48.0, -1)]
value = prices + sum(q * PAYOFFS[kind](prices, k) for kind, k, q in legs)
```

Plotted with matplotlib (A3), that is the **payoff diagram**; less its cost, the **profit diagram**.

## Put-call parity

One identity holds for every price at expiry:

$$
\max(S_T - K, 0) - \max(K - S_T, 0) = S_T - K
$$

A long call and a short put with the same strike and expiry pay exactly what a forward contract struck at $K$ pays
(C7.5). Two things that pay the same in every state must cost the same today, so

$$
C - P = S e^{-qT} - K e^{-rT} = e^{-rT}\,(F - K), \qquad F = S e^{(r - q)T}
$$

with $r$ the continuously compounded rate to expiry, $q$ the asset's income yield and $F$ C7.5's forward. Nothing in
it depends on how volatile the share is, or on anyone's opinion: it is pure no-arbitrage.

| From parity | Consequence |
|---|---|
| a call priced, the put follows | $P = C - S e^{-qT} + K e^{-rT}$ |
| strike at the forward, $K = F$ | the call and the put cost the same |
| a call and a put priced | the forward they imply, $F = K + (C - P)\, e^{rT}$ |
| share, long put and short call at one strike | a riskless payment of $K$, worth $K e^{-rT}$ |

The last row is the **conversion**: a collar whose two strikes meet is economically a sale of the shares for $K$,
paid at expiry. That is why lock-up agreements care how close a collar's strikes are.

With Halcyon's two-year EUR zero rate of 2.5135% (C7.3) and no dividend, a 32 call worth 13.50 implies a 32 put
worth $13.50 - 38.07 + 32 e^{-0.025135 \times 2.0027} = 5.86$. Prices that break parity by more than costs are a riskless
profit or a typing error. Dealer sheets sometimes imply a forward below
$S e^{rT}$ even for a share with no dividend: lending the shares to someone who sells them short earns a fee, so a
holder's carry includes it, like an income.

## Protective puts, covered calls and collars

| Strategy | Legs | At expiry | Premium |
|---|---|---|---|
| protective put | shares, long put | a floor at the strike, all the upside | paid |
| covered call | shares, short call | all the downside, a cap at the strike | received |
| collar | shares, long put, short call | a floor and a cap | the difference |
| zero-cost collar | the call strike chosen so that the premiums cancel | a floor and a cap | none |

For Isobel the collar's floor is 32, 84% of Monday's price, and its cap 48, 126% of it: her 1.5 million shares can be
worth no less than EUR 48,000,000 and no more than EUR 72,000,000 in August 2028. A protective put alone would keep
the upside, but at the bank's 6.68 a share it costs 17.5% of the shares' value for the two years, and the shares must
reach 44.75 before she is better off than unhedged.

A zero-cost collar pays for the floor by selling the upside above the cap. "Zero cost" means no premium changes hands
today; it does not mean nothing was given up, and it does not mean the two legs are fairly priced against each other.
Whether the call she sells is worth what the put she receives is worth is a question about prices, which C7.7 answers.

## The caveat

A payoff diagram is a picture of one day, two years away. Before then the collar's value moves with the share, its
volatility and time (C7.8), and a client who looks at a statement in a year will not see the floor. The floor is in
euros, while the Penroses spend sterling. It holds only if the bank pays, so the bank is now a counterparty to EUR 48
million of the family's wealth. Taxes and the lock-up's wording matter as much as the diagram.
