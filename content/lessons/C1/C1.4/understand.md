## Eight million dollars and three numbers

The Okafor Family Trust is buying a property in New York. Completion is on Monday 3 May 2027, and until then
**USD 8,000,000** sits in cash. Camille has three quotes for the money from Thursday 3 December 2026 to
Thursday 29 April 2027:

| Instrument | Owed by | Quote |
|---|---|---|
| Treasury bill | United States Treasury | 3.28%, discount basis |
| Time deposit | Thornbury Bank | 3.30%, yield basis |
| Commercial paper | Aldermoor Systems | 3.36%, discount basis |

"Which pays the most?" is not answered by the biggest number, because these are not the same kind of number.
By the end of this lesson the bill, which looks the worst, beats the deposit.

## The time value of money

A dollar today is worth more than a dollar in five months, because today's dollar can earn interest in
between. Money-market instruments run for a year or less and use **simple interest**: interest is earned on
the principal only, and paid once, at maturity.

$$
FV = PV \, (1 + r \tau), \qquad PV = \frac{FV}{1 + r \tau}
$$

where $PV$ is the amount today, $FV$ the amount at maturity, $r$ the annual rate as a decimal and $\tau$ the
**year fraction**. Run forwards, the formula says what the deposit pays. Run backwards, it **discounts**: it
says how much must be invested today to have $FV$ on a later date.

## Day counts

$$
\tau = \frac{\text{actual days}}{\text{basis}}
$$

The actual days are calendar days from the start date to the maturity date. The basis is a convention of
the currency's money market:

| Currency | Convention | Basis |
|---|---|---|
| USD, EUR | ACT/360 | 360 |
| GBP, ZAR | ACT/365 | 365 |

```python
from datetime import date

days = (date.fromisoformat("2027-04-29") - date.fromisoformat("2026-12-03")).days   # 147
tau = days / 360      # 0.40833...: a USD year fraction
```

The same quoted rate earns more on ACT/360, because a calendar year holds 365 days of interest at
$r/360$ a day: 3.30% on ACT/360 is 3.3458% on ACT/365. Write `days / 360`, never `days // 360`, which is
integer division and gives a year fraction of 0.

## Yield quotes and discount quotes

A **deposit** is quoted on a **yield basis**: the rate applies to the money invested. USD 8,000,000 at 3.30%
for 147 days pays USD 107,800.00 of interest: $8{,}000{,}000 \times 0.0330 \times 147/360$.

**Treasury bills** and USD **commercial paper** pay no interest. They pay their **face value** $F$ at
maturity and are bought for less, at a price set by the quoted **discount rate** $d$:

$$
P = F \, (1 - d \tau)
$$

The discount is calculated on the face value, which is more than the money invested, so the investor
earns more than $d$. The **money-market yield** is the simple rate a deposit would need to pay the same:

$$
y = \frac{F - P}{P} \cdot \frac{1}{\tau} = \frac{d}{1 - d \tau}
$$

The bill at 3.28% for 147 days costs 98.6607 per 100 of face value, and yields 3.3245%. USD 8,000,000 buys
USD 8,108,601.20 of face value, which is USD 801.20 more at maturity than the deposit pays. A discount rate
always understates the yield, and by more the longer the term.

## Commercial paper and its company

| | Treasury bill | Bank deposit | Commercial paper |
|---|---|---|---|
| Who owes the money | the government | one bank | one company, unsecured |
| Sold before maturity | easily | usually not at all | possible, but the market is thin |
| Typical yield | lowest | in between | highest |

**Commercial paper** is a company's short-term borrowing, up to 270 days in the US market. It yields more
than a bill of the same term because the holder carries the company's credit risk and gives up liquidity. A
deposit is a claim on one bank, and deposit insurance covers a tiny fraction of USD 8 million. "Typical" is a
tendency, not a rule: a bank that is not short of funding can offer less than a bill, as Thornbury does here,
which is exactly why quotes must be compared on one basis rather than by reputation.

## A common basis

To compare quotes, put them through the same machine:

1. **The money**: for the same principal and the same dates, what does each pay at maturity? With equal terms
   this settles "which pays the most".
2. **The rate**: convert every quote to a money-market yield on its currency's basis.
3. **Across terms or bases**: convert to an **effective annual yield**, the rate that, compounded once a year,
   grows the money as much:

$$
\left( 1 + y \tau \right)^{365/\text{days}} - 1
$$

This is A1.1's compound annual growth rate, $(FV/PV)^{1/n} - 1$, with the term in years $n = \text{days}/365$.
It assumes the money could be reinvested on the same terms for a whole year: a convention for comparing, not a
promise about next year's rates.

## The caveat

A higher yield is a payment for something. The commercial paper pays USD 2,685.66 more than the bill, and for
that the family lends USD 8 million to one company, unsecured, on money that must be there on 3 May. The
arithmetic answers "which pays the most". It does not answer "which should the family choose", and Camille
needs both answers in the letter.
