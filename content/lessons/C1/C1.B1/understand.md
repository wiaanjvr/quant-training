# Briefing: the Rademeyer family

**From:** Eleanor Vale, Managing Partner
**For:** the Financial Markets Room
**First meeting:** Monday 2 November 2026, 09:00

## The problem

The Rademeyer family is moving from Cape Town to London and bringing its money to us. Its base currency
from now on is the pound. The portfolio arrives from the previous manager in Cape Town: shares, bonds, funds
and cash in four currencies, and a stake in a South African private equity fund. On Monday I sit down with
the family, and I will not do it with the previous manager's numbers in my hand. Before the meeting I want:

1. **What they own, in pounds.** Every holding valued on Friday 30 October 2026 and converted to sterling.
2. **What it returned.** The twelve months since the previous manager's statement of 30 October 2025, in
   pounds, and how much of that was the investments and how much the currencies.
3. **What it costs to hold.** The charges inside the holdings, in pounds a year.
4. **What it would fetch in a hurry.** If the family needed cash within a week, how much would have settled
   by Friday 6 November, at what cost, and what could not be sold at all.
5. **The book.** One page of text that says all of this, so that I can read it in the car.

## What is in your workspace

| File | Contents |
|---|---|
| `rademeyer_holdings.csv` | the custodian's positions on 30 October 2026: `id`, `kind` (`share`, `bond`, `fund`, `cash` or `private`), `currency`, `quantity` (shares, face value for a bond, units for a fund, the amount for cash, and 1 for the private stake) |
| `fynbos_statement.csv` | Fynbos Growth Partners II's statements for the family's stake: `date`, `nav`, `commitment`, `called`, `management_fee` (a decimal of the commitment a year) |
| `previous_statement.csv` | the previous manager's statement of 30 October 2025: each holding's `value` in its own currency |
| `cash_ledger.csv` | every cash movement since: dividends, coupons, a capital call to the private fund and the previous manager's fees |
| `quotes.csv` | bid and ask on 30 October for MWEI and the bonds (bonds clean, per 100 of face value) |
| `cpit_book.csv` | the Corran trust's order book at 15:00 on 30 October, `side,price,quantity`, in the order the feed sent it |
| `risk.csv` | Ingrid's risk system: each share's daily volatility |
| `prices.csv`, `fx_rates.csv`, `funds.csv`, `fund_prices.csv`, `bonds.csv` | the firm's market data, as in earlier lessons |
| `vh/` | the firm's package: `vh.market` reads the market files (`closes`, `fx`, `funds`, `bonds`, `average_daily_volume`) and `vh.bonds.accrued_interest` is C1.5's accrued interest. Use them; do not rewrite them |

The family and the fund are fictional. Fynbos and the previous manager report in their own way; our data is
our own.

## The rules

**Value, on 30 October 2026.**
- A share at its close; a bond at its clean price plus accrued interest, per 100 of face value; a fund that
  trades on an exchange (ETF, ETC, investment trust) at its market price, and an open-ended fund at its NAV;
  cash at its amount; the private stake at the latest NAV dated on or before the valuation date, which is
  **stale** if it is dated earlier.
- Every value in its own currency, then in pounds through the dollar rates of the same day.
- A holding our data cannot price stops the book. I would rather have no number than a wrong one.

**Return, 30 October 2025 to 30 October 2026.**
- No money came in from outside or was withdrawn. Every dividend, coupon and call moved within the family's
  own accounts, and the previous manager's fees, like any charge, are part of the year's return, so all of it
  is already in the end values. Report the year's dividend and coupon income, and never add it a
  second time.
- Show each currency's return in its own currency, the currency's own move against the pound, and the
  result in pounds. For the whole family, show the return in pounds and the return at constant exchange
  rates: end values at the start date's rates.

**Costs of holding.** Each fund's ongoing charge on its value in pounds, and the private fund's management
fee on the commitment, not on the NAV. The previous manager's fee leaves with the previous manager.

**A sale within a week**, Monday 2 to Friday 6 November, counting only cash that has settled by Friday, by
the desk's conventions from C1.2 and C1.3:
- Shares: no more than 20% of the share's average daily volume (the last 20 trading days to 30 October) a
  day, in whole shares, in equal slices. Shares settle T+1, so only four days of selling count. Each day's
  slice costs $Y \sigma \sqrt{q / V}$ of its value at the 30 October close, with $Y = 1.0$, $\sigma$ from
  `risk.csv`, $q$ the slice and $V$ the average daily volume. No tax on sales.
- Bonds and exchange-traded funds: sold on Monday at the bid, settling T+1. The cost is half the spread on
  the quantity sold. The Corran trust trades too thinly for that: its sale walks the displayed bids in
  `cpit_book.csv` on Monday, as in C1.3, the cost is what the fill gives up against the mid, and whatever
  the book cannot take is unsold for the week.
- Open-ended funds: redeemed at Monday's NAV (use 30 October's), with no spread, settling T+3.
- Cash is available on Monday. The private stake cannot be sold in a week.
- Convert at 30 October's rates and do not cost the conversion.

## Constraints

Standard library and the `vh` package only. Nothing is rounded except in the text of the book. Three parts,
each building on the last: value the book, measure the year and the costs, then the week and the book
itself.
