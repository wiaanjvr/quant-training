# Briefing: the instrument library

**From:** Tobias Harrow, Head of Research
**For:** the Quant Corner
**Commissioned by:** Eleanor Vale

## The problem

At month end three desks valued the Okafor Family Trust and produced three figures. Nobody had made an
arithmetic error. Each desk has its own code, and each set of code holds its own assumptions:

- Research priced the trust's corporate bond at its **clean** price. Portfolio Management priced it
  **dirty**. The difference was the interest the bond had earned since its last coupon.
- Risk added a sterling cash balance to a dollar total without converting it.
- One desk read a custodian record with a negative quantity as a short position. The other two dropped it
  and said nothing.

Eleanor does not want a fourth opinion. She wants **one library that all three desks import**, so that a
holding has one definition and a portfolio has one value. You are to build it. It will be judged the way
any shared dependency is judged: on whether the people who did not write it can rely on it without reading
it.

## Vocabulary and units

These definitions are part of the specification. Where a brief uses one of these words, it means exactly
this.

| Term | Meaning |
|---|---|
| **Instrument** | something a client can hold: a share, a bond, cash, a fund |
| **Quantity** | how much is held: shares, an amount of nominal, a cash balance, fund units |
| **Unit value** | what **one** unit of quantity is worth, in the instrument's own currency |
| **Market value** | quantity times unit value, in the instrument's own currency |
| **Nominal** | a bond's face amount: what is repaid at maturity, and what the coupon is a percentage of |
| **Clean price** | a bond's quoted price **per 100 of nominal**, excluding accrued interest |
| **Accrued interest** | interest earned since the last coupon, per 100 of nominal |
| **Dirty price** | clean price plus accrued interest: what a buyer actually pays, per 100 of nominal |
| **Net asset value** | the total market value of what a fund itself holds; per unit, it is the fund's unit value |
| **Base currency** | the currency a client's portfolio is reported in |
| **Rate** | the number of base-currency units that one unit of another currency buys |

Rates of interest and weights are decimals inside the library: a 4.25% coupon is `0.0425`, a weight of 20%
is `0.2`. Percentages exist only in text that a person will read. The firm's currencies are USD, GBP, EUR
and ZAR.

The accrual convention is the house one, actual/365: accrued interest per 100 of nominal is
$100 \times c \times d / 365$, where $c$ is the annual coupon rate as a decimal and $d$ the number of days
since the last coupon. Real bonds use several conventions, and the finance track covers them. This library
uses one and states it.

## What is to be built

Three parts, delivered in order. Each part's brief gives its interface precisely.

| Part | Delivers | In one sentence |
|---|---|---|
| 1. Model | `Instrument`, `Equity`, `Bond`, `Cash`, `Fund`, `Position`, `position_from_record` | One interface for everything a client can hold, built only from data that has been checked. |
| 2. Portfolio | `Portfolio`, `stream_positions` | Positions aggregated, valued in a base currency, weighted, looked through, and streamed from the custodian's feed. |
| 3. Audit | `audit_trail`, `audited`, `statement` | A record of which valuations ran, and the one statement all three desks send. |

## Constraints

1. **One interface.** Code that values a holding asks the instrument what one unit is worth. It never asks
   what kind of instrument it has. New kinds of instrument will be added by other people, and the library
   must not need editing when they are.
2. **Nothing invalid exists.** A record that cannot be trusted is refused where it enters, with an error
   that says why. An instrument or position that breaks a rule cannot be built. No later code checks again,
   and none guesses.
3. **Values, not variables.** A price on a valuation date is a fact. Instruments and positions cannot be
   changed once built, and two built from the same data are equal.
4. **Currencies are never mixed.** No amount is added to an amount in another currency without a rate. A
   missing rate is an error. It is never assumed to be one.
5. **Each calculation exists once.** The three desks disagreed because the same idea was written three
   times. Inside this library, the value of a position in base currency is defined in exactly one place.
6. **It is typed.** Public functions, methods and properties state what they accept and return.
7. **It is fast enough.** Three hundred portfolios are valued every night. No calculation may grow with the
   square of the number of positions.
8. **Only what you have.** The standard library and Pydantic.

## How it will be assessed

Each part is an independent assessment: three hint levels, hidden cases, and no solution to reveal. The
checks build your objects with the keyword arguments each brief names and read the members it names. They
do not inspect how you built them, with one exception: the public interface must carry type hints.

The hidden cases are what a shared library meets in its first month: an instrument type that did not exist
when you wrote it, a fund that holds another fund, an overdrawn account, a feed with a bad line in the
middle, a run that fails half way. If a rule in a brief says "positive", ask what happens at zero before
the checks ask you.

The design is yours. Whether instruments are plain classes, dataclasses or Pydantic models, where
validation sits, what is inherited and what is composed: these are decisions, and the three questions at
the end of part 3 will ask you to justify the ones that matter. From part 2 onwards the starter contains
the reference solution to the earlier parts, so you can build on it or keep your own.

## What this library is for

It answers one question: what are these holdings worth today, at today's prices and today's rates? It does
not say what they will be worth, whether they were a good purchase, or how the portfolio has performed.
The change between two valuations is not an investment return whenever money has been paid in or taken
out. Keep the library honest about what it measures and the three desks will keep using it.

T.H.
