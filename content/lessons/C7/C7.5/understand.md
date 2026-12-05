# Forwards and futures

The Mahlangu Family Trust will receive a dollar inheritance of USD 4,500,000 on 30 April 2027, and it spends in
rand. Today, 30 October 2026, a dollar costs 17.5294 rand. Camille asks the bank what rate the family can lock in
for April, and the bank says 17.8276. She wants to know where that number comes from, and why it is not today's.
C1.6 gave the formula and C1.8 the payoff; this lesson gives the reason, and applies it to every forward and future
the firm meets.

## The cost of carry

A forward fixes today the price $F$ at which an asset changes hands at time $T$. Nobody needs to guess that
price, because there is a second way to own the asset at $T$: borrow $S$, buy it now, and hold it. Holding costs
the interest on the loan and any storage, and pays any income the asset produces. With continuously compounded
rates (B2.1), financing $r$, storage $u$ and income $q$:

$$
F = S\, e^{(r + u - q)T}
$$

If the forward were higher, a dealer would sell it, buy the asset with borrowed money, carry it and deliver: a
**cash and carry**, with no risk. If it were lower, a dealer would buy the forward and sell or lend out the asset
today: a **reverse cash and carry**. Either way the price is pinned without anyone's opinion.

| Asset | Carry |
|---|---|
| a share or index paying dividends | $r - q$, with $q$ the dividend yield |
| gold | $r + u$, storage small |
| a currency | $r_{\text{quote}} - r_{\text{base}}$: holding the base currency earns its own rate |
| oil, wheat | $r + u - y$, with $y$ a convenience yield (below) |

## Currency forwards

For a currency the "asset" is a deposit in the base currency. C1.6's **covered interest parity** with simple
money-market rates on each currency's day count is the same idea:

$$
F = S\, \frac{1 + r_Q\, \tau_Q}{1 + r_B\, \tau_B}
$$

For the Mahlangus: 182 days, the rand 6M yield 6.859% on ACT/365 and the dollar's 3.343% on ACT/360 give
$F = 17.5294 \times 1.034201 / 1.016901 = 17.8276$. The two forms agree exactly once each simple rate is converted
to a continuous one over the same term, $r = \ln(1 + y\tau)/T$: here 6.744% for the rand and 3.361% for the dollar.

The forward is above spot because rand deposits pay more than dollar ones. A bank that agrees to buy the family's
dollars in April protects itself today by borrowing dollars, selling them for rand and depositing the rand; the
interest difference, 2,982 points or 1.70% over six months, is passed on. Locked in, the inheritance is worth
ZAR 80,224,334, against ZAR 78,882,325 at today's rate.

That premium is not a forecast that the rand will weaken. In the firm's data, the six-month forward was above the
spot rate six months later in 24 of the 30 months from November 2023, because the rand strengthened over the period.

## Valuing a forward after it is struck

A forward struck at $K$ is worth nothing on the day it is agreed. Later, when the forward for the same delivery is
$F_t$, a long position is worth what locking in the difference would be worth today:

$$
f_t = (F_t - K)\, e^{-r (T - t)}
$$

where $r$ is the continuously compounded rate of the currency the price is quoted in (rand, for USD/ZAR), from
today to delivery.

## Futures, margin and basis

A **future** is a standardised forward traded on an exchange and settled every day (C1.8): each evening the day's
change in the settlement price, times the contract size, moves between the two sides' margin accounts. With interest
rates that do not change unpredictably, a future and a forward for the same date have the same price; the difference
is in the cash flows along the way, which a hedger must be able to fund.

The **basis** is spot minus futures, $b_t = S_t - F_t$, and it shrinks to zero at expiry, when the contract becomes
the spot asset. A hedge lifted before expiry does not lock in $F_0$. A family that sells futures at $F_0$ to protect
dollars arriving at time $t$, then buys the futures back and sells the dollars at spot, receives

$$
S_t + (F_0 - F_t) = F_0 + b_t
$$

The uncertainty that remains is **basis risk**. An exchange's December USD/ZAR future sold on 30 April 2026 at
16.0350 and closed on 30 October, when spot was 17.5294 and the future 17.6028, delivered $16.0350 - 0.0734 =
15.9616$ rand per dollar.

## Commodities: contango, backwardation and convenience

Gold can be borrowed and lent, so both arbitrages work and its futures sit close to full carry. Oil is different.
Refiners who hold crude need it, and will not sell it today to buy it back more cheaply through a future. So a
consumption good's futures can sit below full carry, with no arbitrage; the shortfall is its **convenience
yield** $y$:

$$
y = r + u - \frac{\ln(F/S)}{T}
$$

When $y$ exceeds $r + u$ the curve is in **backwardation**, futures below spot; otherwise it is in **contango**.
C1.8's roll cost is the same quantity seen by a fund that keeps buying the next contract.

## The caveat

No-arbitrage pricing gives the price at which a trade carries no risk, given the rates, costs and borrowing it
assumes. It says nothing about where the rand, gold or oil will be. And a gap between a quote and its fair value
is a trade only for someone who can finance, store, borrow and post margin at the rates in the formula.
