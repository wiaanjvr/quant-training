# Briefing: the concentrated founder

**From:** Eleanor Vale, Managing Partner
**For:** the Markets desk
**Client:** the Penrose family, base currency sterling
**Valuation date:** Friday 30 October 2026

## The problem

Isobel Penrose founded Halcyon Data and lives in London. Her family's wealth sits in three places, each with a risk it
did not choose. I want each priced and stressed in sterling, each candidate hedge costed per year, and a recommendation
on which hedges are worth paying for, with what every hedge leaves uncovered.

| Book | What it holds | The risk |
|---|---|---|
| The share | 1,500,000 Halcyon shares (EUR), under the collar signed on 10 August: 32 puts bought, 50 calls sold, expiring 10 August 2028 | a fall in Halcyon; the euro; the bank |
| The ladder | five sterling bonds, gilts and Fairlight Machinery's, worth about GBP 1.77 million | rates, and Fairlight's credit, against the bills |
| The bills | school fees of GBP 96,000 every 1 September to 2033 and care costs of GBP 150,000 every 1 March to 2032 | fixed in sterling: they do not fall when rates rise |
| The euro | Isobel's salary, EUR 300,000 a quarter over the next year | the euro against sterling |

`penrose.json` holds all of it. Halcyon closed at 46.14; one euro bought GBP 0.8676 (the cross of the two `usd_per_unit`
rates in `fx_rates.csv`).

## The data

| File | What it holds |
|---|---|
| `penrose.json` | the shares, the collar, the ladder, the bills and the euro income |
| `hld_quotes_2027.csv`, `hld_quotes_2028.csv` | the bank's out-of-the-money mid prices today for Halcyon options expiring 29 October 2027 and 10 August 2028: `strike,kind,price` |
| `yield_curves.csv`, `bonds.csv` | the firm's curves and the bonds' clean prices today |

## The house rules

- **Options.** Black-Scholes-Merton (C7.7) with $T$ = calendar days / 365, $r$ the EUR zero rate to expiry off C7.3's
  curve, and the bank's stock-borrow charge as an income yield of $q = 0.01$ (C7.6). Each quote's implied volatility
  (C7.9); between quoted strikes, volatilities joined by straight lines in strike. A stress moves the spot and keeps each
  strike's volatility where it is.
- **Bonds and bills.** The sterling curve of C7.3. A bill on a date is discounted at the curve's factor for its calendar
  days / 365. Each bond keeps its own Z-spread over the curve (C7.4), solved today from its clean price and ACT/ACT
  accrued; when the curve moves, the bond is repriced off the moved curve at that same spread. Rate risk is measured by
  moving all seven quotes and rebuilding the curve (C7.3); DV01 is the loss for one basis point, positive when a rise
  costs money (C7.2).
- **Credit.** Fairlight's default probability is C7.4's credit triangle, hazard = spread / (1 - 0.40), over the time to
  each bond's last payment. Risk-neutral, not a forecast.
- **The euro.** Forwards by covered interest parity on the two zero curves (C7.5): sterling per euro for a date $t$ is
  spot times $P_{\text{EUR}}(t) / P_{\text{GBP}}(t)$. Forward points are the interest difference, not an expected loss.
- **Scenarios** are designed, not found: the firm's curve history moves almost only in level.
- **Money** is reported in whole units with thousands separators, and a loss carries a minus sign: GBP -1,234,567.

## What is to be built

| Part | Delivers |
|---|---|
| 1. The share and its collar | `smile_vol`, `collar_value`; the position marked, stressed, and a further put costed |
| 2. The ladder and the bills | `liabilities_value`, `ladder_value`; the surplus, its rate risk, the hedge that removes it, credit |
| 3. The euro and the report | `forward_rates`; the income hedged; `report.md` and the findings |

## How it will be assessed

Each part is an independent assessment: three hint levels, hidden checks and no solution to reveal. Hidden checks run
your functions on sheets, curves, ladders and bills you have not seen. From part 2 the starter carries the reference code
of the earlier parts. No check rewards a hedge for performing well: the checks look at prices, stresses and the figures you
report, against the firm's reference. The report's prose is checked for being there, not for what it argues; that part is
for me.

## What a hedge is

A hedge removes a named risk at a stated cost and leaves everything else. The collar removes Halcyon below 32, gives up
Halcyon above 50, and makes a bank a counterparty to most of the family's wealth. A matched ladder removes the level of
rates, not the shape of the curve or Fairlight's credit. A forward removes the euro's moves, in both directions. Nothing
in this review is a forecast of Halcyon, rates or the euro, and nothing in it is advice until Isobel and her adviser have
weighed it against what the family needs.

E.V.
