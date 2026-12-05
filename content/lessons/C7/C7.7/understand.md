# Black-Scholes

The bank prices Isobel Penrose's collar as one line: buy the two-year 32 puts, sell the two-year 48 calls, zero
premium. Parity (C7.6) ties a call to a put with the same strike, but it cannot say what either is worth, or whether a
32 put is worth what a 48 call is worth. Eleanor wants an independent value for each leg on 10 August 2026. That needs
a model of how the share might move, and one idea that makes the model's prices unarguable.

## Replication and the risk-neutral price

Take one step. The share is at 100 and will be at 120 or 80; a deposit grows by 1.02 meanwhile. A call struck at 100
pays 20 or 0. Buy $\Delta = (20 - 0)/(120 - 80) = 0.5$ shares and borrow $0.5 \times 80 / 1.02 = 39.22$: in both states
the portfolio pays exactly what the call pays, so the call must cost $50 - 39.22 = 10.78$. Nobody's view of whether
the share will rise entered. Rearranged, the same price is

$$
C = \frac{p\,C_u + (1 - p)\,C_d}{1.02}, \qquad p = \frac{1.02 - 0.8}{1.2 - 0.8} = 0.55
$$

an expectation, discounted at the riskless rate, under the probabilities $p$ that make the share itself earn only that
rate. These are **risk-neutral probabilities**: not a forecast, but the weights at which every price in the model is
consistent. **Risk-neutral valuation** prices any derivative the same way: the expected payoff under those weights,
discounted at $r$.

## The model and the formula

Black and Scholes let the steps become continuous. Under the risk-neutral measure the log of the price at expiry is
normal (B3's lognormal):

$$
\ln S_T \sim N\!\left(\ln S + \left(r - q - \tfrac{1}{2}\sigma^2\right) T,\; \sigma^2 T\right)
$$

with $\sigma$ the share's volatility, the annual standard deviation of its log returns. The price of a call is the
discounted expected payoff, an integral of the payoff against the lognormal density (B3.5's LOTUS, B2.4's integral):

$$
C = e^{-rT} \int_K^\infty (s - K)\, f(s)\, ds = S e^{-qT} N(d_1) - K e^{-rT} N(d_2)
$$

$$
d_1 = \frac{\ln(S/K) + \left(r - q + \tfrac{1}{2}\sigma^2\right) T}{\sigma \sqrt{T}}, \qquad d_2 = d_1 - \sigma\sqrt{T}
$$

and the put follows from parity: $P = K e^{-rT} N(-d_2) - S e^{-qT} N(-d_1)$. $N$ is the standard normal cdf
(`scipy.stats.norm.cdf`), and $N(d_2)$ is the risk-neutral probability that the call ends in the money. The share's
expected return appears nowhere: replication removed it.

Only $\sigma$ is not on a screen. The firm's independent estimate is Halcyon's **historical volatility**: the sample
standard deviation (`ddof=1`) of its last 252 daily `log_return`s, $\ln(P_t / P_{t-1})$, times $\sqrt{252}$: 48.60% on
10 August. With the two-year EUR zero rate of 2.5135% (C7.3), $T = 731/365$ and no dividend:

| Leg | Bank | At 48.60% | At 40% | At 55% |
|---|---|---|---|---|
| 32 put, bought | 6.68 | 5.86 | 4.38 | 6.96 |
| 48 call, sold | 7.37 | 7.85 | 6.00 | 9.21 |

At the firm's estimate, the call Isobel sells is worth 1.99 a share more than the put she buys: EUR 2.99 million on 1.5
million shares, against the EUR 1.04 million that even the bank's own prices show.

## Three cross-checks

A formula typed once is a formula typed wrongly once. Price the same option three independent ways.

- **Parity.** Call less put must equal $S e^{-qT} - K e^{-rT}$ to the last digit.
- **A binomial tree.** Repeat the one-step argument over $n$ steps of $\Delta t = T/n$ with Cox, Ross and
  Rubinstein's moves $u = e^{\sigma\sqrt{\Delta t}}$, $d = 1/u$ and $p = (e^{(r - q)\Delta t} - d)/(u - d)$, working
  backwards from the payoffs and discounting by $e^{-r\Delta t}$ each step. For the 32 put the error against the formula
  is 0.177 with 10 steps, 0.010 with 100 and 0.002 with 1,000, shrinking roughly like $1/n$ and wobbling between odd
  and even $n$. A tree also handles early exercise, which the formula cannot.
- **Monte Carlo.** Draw $Z$ from `rng.standard_normal(n)`, set $S_T = S e^{(r - q - \sigma^2/2)T + \sigma\sqrt{T} Z}$,
  and average the discounted payoffs. B3.8's standard error, $e^{-rT}\hat\sigma_{\text{payoff}}/\sqrt{n}$, says how far
  to trust it: with 100,000 paths the 32 put comes out at 5.869, standard error 0.024, against the formula's 5.859.
  Four times the paths halve the error. Simulation is slow for a plain option, and the only general method for a payoff
  that depends on the whole path.

```python
z = rng.standard_normal(n)
terminal = spot * np.exp((rate - vol**2 / 2) * years + vol * np.sqrt(years) * z)
paid = np.exp(-rate * years) * np.maximum(strike - terminal, 0.0)
price, standard_error = paid.mean(), paid.std(ddof=1) / np.sqrt(n)
```

## What the model assumes

| Assumption | For Halcyon |
|---|---|
| volatility is constant and known | it moves, and 48.60% is one year's estimate; dealers' prices imply other numbers at other strikes (C7.9) |
| log returns are normal | Halcyon's daily returns have fat tails (B3.4): large falls happen more often than the normal allows |
| hedging is continuous and free | the bank rebalances daily, pays spreads, and must borrow shares to sell (C7.10) |
| interest rates are constant | over two years they are not, though the effect here is small |
| no dividends, and shares can be borrowed freely | Halcyon pays none, but borrowing costs about 1% a year on the bank's sheet |

## The caveat

The formula is exact; its input is not. Between 40% and 55% volatility the put's value moves from 4.38 to 6.96, and the
estimate came from one year of one share's history. The model's probability of finishing below the floor, 50.7%, is a
risk-neutral weight and not a forecast. An independent value is a range with an assumption beside it, and the right
use of it here is to ask the bank why its 32 put is dear and its 48 call cheap.
