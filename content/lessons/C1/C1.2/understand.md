## The payment that bounced

On Monday 23 November the Whitlock Family Trust asked for USD 150,000. Dev's cash forecast said the account
could pay it and still hold USD 51,200.90. The custodian refused the payment: the account held USD 47,810.00
of cash that could be paid out. The missing money was the proceeds of Thursday's sale of 18,500 units of
the Halberd Active Equity Fund (HAEF). The sale was real and its price was fixed, but the cash was not due
until Tuesday.

Dev's spreadsheet counts a trade the moment it is agreed. The custodian counts it when it settles. To
forecast cash you need both dates, and to know who holds what in between, you need to know who takes part
in a trade.

## Who takes part in a trade

| Participant | Role in a Vale & Harrow trade |
|---|---|
| Buy side | Investors and the people who manage their money: wealth managers like the firm, asset managers, pension funds, insurers. They decide what to buy and sell. |
| Sell side | Brokers who execute the buy side's orders, and market makers who quote prices at which they will buy and sell, earning the gap between the two. |
| Exchange | Matches buy and sell orders and publishes the prices. |
| Clearing house (central counterparty) | Steps between buyer and seller once a trade is agreed, so that each faces the clearing house rather than a stranger who might fail. |
| Central securities depository | Keeps the register of who owns which securities. Settlement happens on its books. |
| Custodian | Holds the client's securities and cash in the client's name, collects dividends and reports settled positions. The firm decides; the custodian holds. |
| Regulator | Sets and enforces the rules: how client assets are protected, how orders must be executed, what must be reported. |

## Primary and secondary markets

In the **primary market** an issuer sells new securities for cash: a company floating its shares, a
government auctioning bonds, a company placing new shares with investors. The money goes to the issuer. In
the **secondary market** investors trade existing securities with each other, usually on an exchange, and
the company receives nothing. Almost every trade the firm makes is secondary.

An open-ended fund is the exception worth knowing. The Whitlocks did not sell their HAEF units to another
investor: the fund bought them back and cancelled them at the next net asset value (NAV) it calculated,
and pays for them out of its own assets. Dealing directly with the issuer is how a primary market works,
which is why the fund, not an exchange, sets the timetable.

## Clearing and settlement

The **trade date** (T) is the day the price and quantity are agreed. **Clearing** works out, and
guarantees, what each side owes. **Settlement** is when it is paid: the shares move to the buyer and the
cash to the seller at the same moment (delivery versus payment), so neither side can be left with nothing.

| What was traded | Settles | Where the cycle comes from |
|---|---|---|
| Shares and exchange-traded funds | T+1 | the cycle in the firm's markets, as this course models them |
| HAEF fund units | T+3 | the fund's prospectus: redemptions are paid three business days after dealing |

Cycles count **business days**: Monday to Friday, and the firm's data has no public holidays. A share sold
on Friday at T+1 settles on Monday. Settlement cycles have shortened over the decades, from T+3 to T+2 to
T+1, and they still differ between markets and products. A cycle is a fact about an instrument that you look
up, not a constant you assume.

Between the two dates the position is split:

- **Economic exposure moves on the trade date.** The price is fixed, and whatever the market does next is
  the buyer's gain or loss.
- **Ownership and cash move on the settlement date.** Until then the seller's custodian still holds the
  shares, and the buyer still holds the cash.

So the firm keeps two views of every account. The **trade-date view** (the firm's order system) counts
every agreed trade, and is right for exposure and performance. The **settled view** (the custodian's
statement) counts only what has settled, and it is the only cash that can be paid out.

## Dates in Python

ISO text sorts in time order, but it cannot count business days. The standard library's `datetime`
module can:

```python
from datetime import date, timedelta

thursday = date.fromisoformat("2026-11-19")
print(thursday.weekday())                # 3: Monday is 0, Sunday is 6
friday = thursday + timedelta(days=1)    # one calendar day later
print(friday.isoformat())                # 2026-11-20, back to ISO text
print((date.fromisoformat("2026-11-24") - thursday).days)   # 5 calendar days
```

A day is a business day when its `weekday()` is below 5. `date.fromisoformat` also validates:
`"2026-11-31"` raises `ValueError`, because November has thirty days, even though the text sorts and
compares like any other.

## Order types

How an order executes is a choice, and each choice gives something up.

| Order | Instruction | Certain | Not certain |
|---|---|---|---|
| Market | Trade now at the best price available | that it executes | the price |
| Limit | Trade only at the limit price or better | the worst price | that it executes |
| Stop | When the market reaches the stop price, send a market order | when it is triggered | the price it then gets |

The firm models each order against a **quote**: the **bid** is the best price a buyer will pay now, and the
**ask** the best price a seller will accept. A buy executes at the ask and a sell at the bid. A buy limit
executes when the ask is at or below the limit; a sell limit when the bid is at or above it. A sell stop is
triggered when the bid falls to the stop or below, and a buy stop when the ask rises to the stop or above;
either then executes at that same quote, like a market order.

A stop is not a guaranteed price. If a company announces bad news over a weekend and Monday's bid opens at
47.80, a sell stop at 52.00 is triggered and sells at 47.80. A **stop-limit** order refuses to sell below a
second, limit price, at the cost of perhaps not selling at all.

## The caveat

Settlement can fail: a counterparty does not deliver, an instruction is wrong, or shares are still in
transit from a client's previous custodian. A settled view built from the blotter assumes that every trade
settles on its due date. A cash forecast should say so, and a payment that depends on a settlement due the
same day should wait for the cash to arrive.
