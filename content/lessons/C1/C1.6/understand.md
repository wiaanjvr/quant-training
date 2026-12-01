## Up 8% in dollars, down 6% in rand

The van der Merwe Family lives in Johannesburg and spends rand. Their dollar account at the firm grew from
USD 2,750,000 on 31 December 2024 to USD 2,970,000 on 31 December 2025: a return of 8.0%. Their annual
statement, which is in rand, shows the same account falling from ZAR 53.00 million to ZAR 49.80 million: a
return of -6.0%. Mrs van der Merwe wants to know which number is wrong. Neither is. They answer different
questions, and the difference between them is the price of a dollar in rand.

## Quotes: the price of one currency in another

An exchange rate is a price. A quote names two currencies, **BASE/QUOTE**, and says how many units of the
quote currency buy one unit of the base currency: USD/ZAR 16.7664 means one US dollar costs 16.7664 rand.

The firm's `fx_rates.csv` stores every currency the same way, as `usd_per_unit`: the US dollars that one
unit of the currency buys. On 31 December 2025:

| Currency | `usd_per_unit` | Market quote | Reads as |
|---|---|---|---|
| GBP | 1.233958 | GBP/USD 1.2340 | dollars per pound |
| EUR | 1.122777 | EUR/USD 1.1228 | dollars per euro |
| ZAR | 0.059643 | USD/ZAR 16.7664 | rand per dollar |

Sterling and the euro are quoted the way the file stores them. The rand is quoted the other way round, so
the dealer's number is the **inverse** of the file's: $1 / 0.059643 = 16.7664$. Before you use any rate,
say which currency it is the price of. The dollar has no row in the file: one dollar is always worth one
dollar.

"Base" is used twice in this lesson. In a quote it means the currency being priced. A family's **base
currency** is the one it reports and spends in. A rand family valuing its dollars needs USD/ZAR: the
dollar is the base of the quote, and the rand is the family's base currency.

## Cross rates

Two rates against the dollar give the rate between any two currencies, the **cross rate**:

$$
\text{units of } Q \text{ per one } B = \frac{\text{USD per } B}{\text{USD per } Q}
$$

Rand per pound on 31 December 2025 is $1.233958 / 0.059643 = 20.6891$. With the dollar added to the table,
inversion is a cross rate too:

```python
usd_per_unit = {"USD": 1.0, "GBP": 1.233958, "EUR": 1.122777, "ZAR": 0.059643}
zar_per_gbp = usd_per_unit["GBP"] / usd_per_unit["ZAR"]     # 20.689...
zar_per_usd = usd_per_unit["USD"] / usd_per_unit["ZAR"]     # 16.766...
```

## Local return and base-currency return

A foreign holding has two returns:

- the **local return** $r_{\text{local}}$, in the currency the asset is priced in;
- the **currency return** $r_{\text{fx}}$, the change in the price of that currency measured in the base
  currency.

Converting both values into the base currency gives

$$
1 + r_{\text{base}} = (1 + r_{\text{local}})(1 + r_{\text{fx}}), \qquad r_{\text{fx}} = \frac{S_1}{S_0} - 1
$$

where $S_0$ and $S_1$ are the base-currency prices of one unit of the foreign currency (here, rand per
dollar) at the start and at the end. For the van der Merwes:

$$
r_{\text{fx}} = \frac{16.7664}{19.2715} - 1 = -0.1300, \qquad r_{\text{base}} = 1.08 \times 0.8700 - 1 = -0.0604
$$

Two traps sit in this calculation.

**Which way round.** The rand rose 14.9% against the dollar: USD per ZAR went from 0.051890 to 0.059643.
The dollar fell 13.0% against the rand. It is the same move expressed in two directions, and
$1 / (1 + 0.1494) - 1 = -0.1300$. A rand family holding dollars needs the second number.

**Adding instead of multiplying.** $0.08 - 0.13 = -0.05$ is close, but wrong. It leaves out the cross term
$r_{\text{local}} \times r_{\text{fx}} = -0.0104$: the currency loss on the dollar gains themselves. On a
large account, a percentage point is real money.

## Forwards and covered interest parity

A **forward** contract fixes today the rate at which two currencies will be exchanged on a later date. Its
rate follows from interest rates, not from anyone's view of the currency. A bank that agrees to buy dollars
for rand in three months can protect itself today: borrow dollars, convert them to rand at spot and deposit
the rand. On the day, the rand deposit has grown at the rand rate and the dollar loan at the dollar rate.
The only forward that leaves no free money on the table is

$$
F = S \times \frac{1 + r_Q \, \tau_Q}{1 + r_B \, \tau_B}
$$

where $S$ is spot in units of $Q$ per one $B$, $r_Q$ and $r_B$ are the simple money-market rates of the
quote and base currencies, and $\tau = \text{days} / \text{basis}$ with C1.4's day counts: 360 for USD and
EUR, 365 for GBP and ZAR. This is **covered interest parity**.

On 31 December 2025 the three-month government yields in `yield_curves.csv` were 0.04246 for the dollar
and 0.07498 for the rand, and 31 March 2026 was 90 days away:

$$
F = 16.7664 \times \frac{1 + 0.07498 \times 90/365}{1 + 0.04246 \times 90/360} = 16.8970
$$

The forward is above spot because rand interest rates are higher, not because anyone expects the rand to
fall. A dealer would use interbank rates; government bill yields stand in for them here, a simplification.

## Hedging

To **hedge** the dollar account, the family sells dollars forward: today they agree to deliver $N$ dollars
in three months at $F$ rand each. On that day the account is worth $V_1$ dollars and spot is $S_1$, so in
rand they hold

$$
V_1 S_1 + N (F - S_1)
$$

With $N = V_0$, the starting value, whatever the dollar loses against the rand the forward gains, except on
the gains made during the quarter. What remains is roughly the local return plus the **forward premium**
$F / S - 1$, here +0.78% for the quarter: the gap between rand and dollar interest rates. A rand family
hedging dollars is paid that gap. A dollar family hedging rand pays it.

Families hedge because they spend in their base currency: school fees, a house, an income in retirement.
Others leave currency exposure open because a foreign currency can diversify a home economy's risks, and
because a hedge removes the currency's surprises in both directions, the pleasant ones included.

## The caveat

Both statements are true. The dollar figure says how the investments did; the rand figure says what the
family can spend. A year in which the rand rose 15% is not evidence that it will rise again: the next year
the same exposure could add 15% instead. The forward is arithmetic about interest rates, not a forecast.
