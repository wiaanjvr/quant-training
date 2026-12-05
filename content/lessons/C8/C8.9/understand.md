# Statistical arbitrage

Halvard Ostrand is one company with two listings: Halvard Ostrand plc in London (HOPL, in pounds) and Halvard Ostrand
NV in Amsterdam (HONV, in euros). An equalisation agreement gives one NV share exactly the dividends and rights of two
plc shares, so in a common currency two HOPL shares should cost what one HONV share costs. For years London has traded
below that parity. An adviser calls it free money: buy London, sell Amsterdam, wait. Eleanor wants to know what could
go wrong before it converges.

## Pairs, spreads and cointegration

A **pairs trade** holds one asset long and a related one short, betting on the gap between them rather than on either
price. It only makes sense if the gap is **stationary**: if it wanders off like a random walk, there is nothing to come
back to. C8.5 gave the test: two prices that each have a unit root but whose combination is stationary are
**cointegrated**.

Usually the combination has to be estimated: regress one log price on the other and test the residuals with
Engle-Granger's stricter critical value, -3.34, because least squares chose the slope to make them look stationary. A
dual listing is the rare case where the combination is **known by contract**. In US dollars the London line's log
discount to parity is

$$
d_t = \ln\big(2\,P^{\text{HOPL}}_t\,\text{GBP}_t\big) - \ln\big(P^{\text{HONV}}_t\,\text{EUR}_t\big)
$$

with each price converted at its own currency's rate (US dollars per unit) on the same day: without the conversion the
"spread" would mix the company with the pound and the euro. Nothing is fitted, so the ordinary Dickey-Fuller test with a
constant, and its -2.86, applies to $d_t$ directly.

Over 783 days the discount averaged $-7.3\%$ with a standard deviation of 3.3 points. Each log price on its own has a
Dickey-Fuller $t$ of about $-1.7$ and $-1.8$ (random walks, as far as the test can tell); the discount has $-3.14$. Its
AR(1) coefficient is $\hat\phi = 0.975$ a day (C8.8's half-life): a deviation from the average halves in about **27
trading days**. Note what it reverts to: its own average of about $-7\%$, not zero. Convergence to parity is a different
trade, and nothing in the data says it will happen.

## Trading a spread: entry, exit and stop

A rule turns the spread into positions, decided at each close from information available then. The firm's version
standardises the discount against its own recent past, a **trailing z-score** over 126 days (C8.5's rolling window,
never centred), and then:

| State | Rule |
|---|---|
| flat | $z \le -2$: buy London, sell Amsterdam (+1); $z \ge 2$: the reverse (-1) |
| long (+1) | close when $z \ge -0.5$ (it came back); stop out when $z \le -4$ |
| short (-1) | the mirror image |
| after a stop | wait until $\lvert z \rvert < 2$ before trading again |

Each leg is one unit of capital, so the position earns roughly the change in $d_t$. Costs are paid on both legs (C8.7).
On Halvard Ostrand the rule traded eight times in two and a half years and earned about 4.9% a year after 10 bps per
unit traded, with a Sharpe ratio of 0.75.

## Limits to arbitrage: why spreads widen first

A mispricing that is bound to close can still ruin the arbitrageur, because the position must survive the path.

- **The spread can widen.** In the autumn sell-off of 2025 London holders were forced sellers and the discount went
  from about $-2\%$ to $-18\%$ in seven weeks. A trade opened at $-11.3\%$ watched it move 6.8 points against it.
- **Leverage turns points into capital.** At USD 25 million a leg on USD 10 million of capital, 6.8 points is 17% of the
  capital. A lender or prime broker that asks for more margin at that moment can force the sale at the worst price.
- **Carry runs while you wait.** Borrowing the shares you sell costs a fee, and the long leg must be funded: here about
  1.25% a year of one leg, which a slow convergence eats into.
- **The link can change.** The equalisation agreement could be amended, the company could unify its listings on other
  terms, or the borrowed shares could be recalled.
- **Statistics lag.** On the data before the widening the Dickey-Fuller $t$ was $-2.72$: the test could not even
  confirm that the discount reverts, because 500 days of a slow process are not many.

A trailing z-score stop has a weakness of its own: the window's mean moves with the spread, so during a slow widening
the z-score understates how far the discount has gone. Here the $-4$ stop never fired.

## The caveat

Halvard Ostrand's history is simulated, with a widening written into it, and one history is one draw. The reason to
believe in the trade is economic, the agreement; the reason to size it modestly is that the path, not the destination,
decides who is still holding it when it converges.
