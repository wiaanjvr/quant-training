# Briefing: the data desk audit

**From:** Eleanor Vale, Managing Partner
**For:** the Quant Corner
**Specifications by:** Dev Raman (parts 1 and 2) and Tobias Harrow (part 3)

## The problem

On 17 November 2025 the firm moved twelve of the shares it holds to a new price vendor, and the reporting
system began reading their closes from the vendor's daily feed. Every other price still comes from the
**price master**, the history of official closes that Dev has kept by hand for years. Dev never quite
trusted the vendor, so he kept official closes for the twelve as well. Nobody has compared the two.

The year-end reports cover the period from the close on **17 November 2025** to the close on
**30 October 2026**. Before I sign them I want three things.

1. **Every discrepancy, with its cause.** The custodian's position statement against our holdings, the
   vendor's feed against the master, the custodian's transaction export against our transactions.
2. **A repaired price history, and corrected returns.** From January the master stops: Dev cannot keep it
   by hand for ever. The vendor's feed must be repairable on its own, with every repair written down, and
   I want to see that returns computed from the repaired feed agree with returns computed from the
   master. The reporting system's own return code is also under suspicion.
3. **Proof.** Each family's money-weighted return beside its time-weighted return, tests that show the key
   numbers are right, and a chart a family can read.

## The files, as they arrive

| File | From | As it arrives |
|---|---|---|
| `custodian_positions_2026-10-31.csv` | the custodian | two lines of preamble, the header on line 3, quantities with thousands separators, `n/a` for an unknown price, dates as DD/MM/YYYY, and a `TOTAL` line with the custodian's control total of quantities |
| `prices_feed_with_gaps.csv` | the vendor | `date`, `ticker`, `close`, `volume`, one row per share per business day for the twelve shares; a close may be empty |
| `transactions_export.csv` | the custodian | September 2026; a UTC `timestamp` instead of a date, and some amounts written with a currency code and separators, such as `USD -12,500.00` |
| `holdings.csv`, `prices.csv`, `transactions.csv` | our books | clean tables: positions at 30 October 2026, the price master (official closes, already adjusted for splits), every transaction since the accounts opened |
| `accounts.csv`, `clients.csv`, `fx_rates.csv` | our books | each account's family (`client_id`) and currency, each family's base currency, and US dollars per unit of EUR, GBP and ZAR for every business day |
| `corporate_actions.csv` | operations | share splits: `ticker`, `effective_date`, `ratio` (new shares for each old one) |

Business days are Monday to Friday; this data has no public holidays. Each account holds one currency.
A transaction's `amount` is the cash it moves in the account's currency: positive when cash comes in
(deposits, sales, dividends), negative when it goes out (withdrawals, purchases, fees).

## What is to be built

| Part | Delivers | In one sentence |
|---|---|---|
| 1. Reconcile | `reconcile_positions`, `reconcile_prices`, `reconcile_transactions` | Every difference between what arrived and our books, one row each, with a cause from a fixed list. |
| 2. Repair | `repair_prices`, `valuation`, and the reporting system's `daily_returns` and `monthly_returns`, corrected | A complete price history from the feed alone with an audit trail, daily account values, and time-weighted returns that can be trusted. |
| 3. Prove | `family_totals`, `money_weighted_return`, `chart_pack`, and tests | Each family's figures in its own currency, its money-weighted return, a two-panel chart, and tests that prove the key numbers. |

## The returns the reports use

An account's **value** at a close is its cash (the running total of every amount up to and including
that date) plus each holding's quantity times that day's close. **External flows** are deposits and
withdrawals only: the client's own decisions. Dividends and fees stay inside the account, so returns are
after fees. Flows are taken at the close of the day they happen.

The **time-weighted return** measures the management, not the client's timing. Each day's return is

$$r_t = \frac{V_t - F_t}{V_{t-1}} - 1$$

where $V_t$ is the value at day $t$'s close, $V_{t-1}$ the value at the previous close and $F_t$ that
day's external flow. A day whose previous value is zero (an account not yet open) is not measured. Daily
returns compound: a month's or a period's return is $\prod (1 + r_t) - 1$.

The **money-weighted return** measures what the family's own money earned, timing included. It is the
rate $r$ at which the first value and every later flow, each growing for the fraction of the period still
to run, add up to the last value:

$$V_0 (1 + r) + \sum_t F_t \, (1 + r)^{(T - d_t)/T} = V_T$$

where $d_t$ is the number of calendar days from the first date to the flow's date and $T$ the number of
calendar days in the period. If the value on the first date is zero, the period starts at the first close
with a value above zero.

Both are **returns for the period**, as decimals, **not annualised**. The period is a little under a
year, and a figure for less than a year is never stretched to a full one: that would extrapolate
performance nobody has yet earned. The GIPS performance standards forbid it, and so does this firm.

## Constraints

1. **Every difference has exactly one cause,** chosen from a fixed list in a stated order, so that causes
   can be counted and each one tells someone what to do.
2. **Nothing is mended in silence.** Every repaired or estimated price appears in an audit trail with the
   value that arrived, the value that replaced it and why.
3. **Our books are evidence.** No function changes the files or DataFrames it is given.
4. **Same input, same output.** Every ordering is specified. Two runs give identical tables.
5. **Units are stated.** Returns are decimals. Values are in the account's currency; a family's figures are
   in the family's base currency, converted at each day's rates.
6. **The scientific stack.** pandas, NumPy, SciPy and matplotlib.

## How it will be assessed

Each part is an independent assessment: three hint levels, hidden cases and no solution to reveal. The
hidden cases are the faults the real files happen not to contain: a position on one side only, a price
wrong by a factor of a hundred, a genuine fall that must not be repaired, a family whose money arrived
half way through the year. From part 2 onwards the starter includes the reference solution to the earlier
parts that it builds on.

## What an audit can and cannot do

A reconciliation proves that two records agree, and names the reasons where they do not. It cannot prove
that a figure both records share is true. A repaired price is an estimate, however good. A return is a
statement about the past. The questions at the end of part 3 will ask you to say exactly how much your
own work proves.

E.V.
