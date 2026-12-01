## Oil up 21%, the oil fund down 6%

In April 2025 the Delacroix Family bought units of the Larchmont Brent Oil Fund, an exchange-traded fund
(fictional, like every fund in this course) that promised "exposure to Brent crude". They expected it to
follow the oil price. Over the next twelve months Brent rose from USD 45.96 to USD 55.71 a barrel, +21.2%
in the firm's data. The fund's units fell 5.8%. Nobody stole anything. The reason is in what the fund
actually owns, and it is the gateway to derivatives: contracts whose value comes from another price.

## Commodities and the futures curve

A commodity's **spot price** is the price for delivery now. Oil has to be stored, insured and financed
while you hold it, and no fund keeps tankers. So commodity funds hold **futures**: exchange-traded
contracts to buy a fixed quantity on a set future date at a price agreed today. The prices for successive
delivery months form the **futures curve**. Here is the curve in the fund's file on 2 April 2025:

| Contract expiring | Price (USD per barrel) |
|---|---|
| April 2025 (expiring that day) | 45.96 |
| May 2025 | 47.06 |
| June 2025 | 48.10 |

When later contracts cost more, the curve is in **contango**. The gap pays whoever stores the oil until
then: storage, insurance and the interest on the money tied up. In a glut, when the tanks are nearly full,
storage is dear and the contango steepens. When oil is scarce, later contracts cost less than oil now, and
the curve is in **backwardation**: having the barrel today is worth something extra.

## Rolling

A future expires, so a fund that wants to stay invested must, each month, sell the contract about to expire
and buy the next one: the **roll**. In contango it sells the cheaper contract and buys the dearer one. As a
contract approaches expiry its price converges to spot, so over one month the fund earns

$$
1 + r_{\text{fund}} = \frac{S_{k+1}}{F_k} = \frac{S_{k+1}}{S_k} \times \frac{1}{1 + c_k}, \qquad c_k = \frac{F_k}{S_k} - 1
$$

where $S_k$ is spot (the expiring contract) at the $k$-th roll, $F_k$ the price paid for the next contract,
and $c_k$ the contango. (A real fund also earns interest on the cash it holds against its contracts and
pays its charges; this lesson leaves both out to isolate the roll.) Over twelve rolls the spot ratios multiply to $S_{\text{end}} / S_{\text{start}}$,
and the contango factors to $\prod_k (1 + c_k)$. For the Delacroix year that product was 1.287, so

$$
1 + r_{\text{fund}} = \frac{1.212}{1.287} = 0.942
$$

A contango of about 2% a month, ordinary in a glut, cost the fund over a fifth of its value in a year. The
spot price is not something an investor can hold: a fund's return is the roll's return. A **physical** gold
product is different. KGLD owns allocated bullion, which is cheap to store, so it follows the gold price
less its 0.25% charge, with no roll at all.

## Derivatives as payoffs

A **derivative** is a contract whose value at expiry depends on an **underlying** price $S_T$. Per unit of
the underlying, for a long position:

| Contract | Payoff at expiry | Who must do what |
|---|---|---|
| Forward at price $K$ | $S_T - K$ | both sides must trade at $K$ |
| Future at price $K$ | $S_T - K$, settled day by day | the same, through a clearing house |
| Call option, strike $K$ | $\max(S_T - K, 0)$ | the buyer may buy at $K$; the seller must sell if asked |
| Put option, strike $K$ | $\max(K - S_T, 0)$ | the buyer may sell at $K$; the seller must buy if asked |

A short position has the opposite payoff. An option buyer pays a **premium** at the start, so the profit
is the payoff less the premium, and the seller keeps the premium whatever happens. How that premium is
priced is a later module's subject (C7); here the premium is given. Payoffs are small functions, and a dict
of lambdas keeps them together:

```python
PAYOFFS = {
    "call": lambda spot, strike: max(spot - strike, 0.0),
    "put": lambda spot, strike: max(strike - spot, 0.0),
}
print([PAYOFFS["put"](s, 50.0) for s in (40.0, 50.0, 60.0)])    # [10.0, 0.0, 0.0]
```

C1.6's currency forward is a forward like any other. A family that sold USD 2,970,000 forward at 16.8970
rand per dollar, with spot at 17.4000 on the day, has a payoff of $-2{,}970{,}000 \times (17.40 - 16.897)$,
or ZAR -1,493,910, offset by an account that is worth that much more in rand.

## Leverage and margin

Entering a future costs nothing, so the exchange's clearing house asks both sides for **initial margin**:
collateral of a few per cent of the contract's value. Every day the contract is settled: the day's price
change times the contract size moves from the loser's margin account to the winner's (**variation
margin**). If an account falls below the **maintenance margin**, its holder receives a **margin call** and
must pay enough to restore the initial margin, or the position is closed.

$$
\text{leverage} = \frac{\text{contract size} \times F}{\text{initial margin}}
$$

One Brent contract is 1,000 barrels. At USD 60 that is USD 60,000 of oil; with USD 6,000 of initial margin
the leverage is 10. A fall of 5%, USD 3 a barrel, costs USD 3,000: half the margin. Losses are on the full
exposure, so they can exceed everything deposited.

## The caveat

A payoff table shows the end, not the path. A leveraged holder can be forced out by margin calls before a
price recovers. The cost of rolling depends on the shape of the curve, which changes: in backwardation the
same fund would have beaten spot. None of this says where oil goes next.
