# Briefing: the company financial analysis tool

**From:** Tobias Harrow, Head of Research
**For:** the Quant Corner

## The problem

Every analyst builds the same pack for every company: the standard ratios, a comparison with the sector, a
paragraph on earnings quality and a page of charts. Each builds it by hand, slightly differently, and none of
them checks the statements first. Last month a pack went to the investment committee built on a cash flow
statement with a transposed figure. Research wants **one command** that does it the same way for every
company, and refuses to do it at all on figures that do not add up.

## The data

Five files from the firm's data, in your workspace:

| File | What it holds |
|---|---|
| `securities.csv` | `ticker`, `name`, `sector`, `currency`, `listed`, `beta` for the sixty companies |
| `income_statement.csv`, `balance_sheet.csv`, `cash_flow.csv` | the statements, FY2021 to FY2025 (the balance sheet also has FY2020, which opens FY2021), in millions of the listing currency |
| `prices.csv` | daily closes to 30 October 2026 |

Column names, signs and conventions are those of lessons C2.1 to C2.9: cash flow outflows are negative,
working-capital days use year-end balances and a 365-day year, and the accrual ratio divides by average
total assets. Banks and insurers use a simplified template: no cost of sales, receivables, inventory or
payables, and an EBITDA, interest line and free cash flow that are modelling quantities, not figures an
analyst would use for a bank.

## What is to be built

| Part | Delivers | In one sentence |
|---|---|---|
| 1. Checked figures | `load_company`, `articulation`, `assert_articulates` | Any company's statements, loaded and tested against eleven accounting identities, with a refusal that names the first break. |
| 2. Ratios and peers | `ratios`, `peer_table` | Thirteen standard ratios for every year, and the company against its sector median on the latest close and the accounts known on that date. |
| 3. The pack | `quality_flags`, `chart_pack`, `analysis_pack`, and tests | Earnings-quality flags, a four-panel page, and the one command that assembles everything. |

## Constraints

1. **Check before use.** No ratio is computed from statements that do not articulate. A break is reported
   with the identity and the year, never silently passed over.
2. **Honest about the template.** For Financials, every measure that rests on cost of sales, working
   capital, EBITDA, interest as a cost of financing, or free cash flow is undefined (`NaN`), and every flag
   that rests on them is not applicable (`None`). A bank's DSO is not zero; it does not exist.
3. **Point in time.** The pack values a company on the latest close in `prices.csv`, with the latest fiscal
   year published by that date (FY t is known from 1 March of year t + 1).
4. **Undefined is not a number.** Ratios with a zero or negative denominator are `NaN`, never infinite.
5. **Any company, any delivery.** Every function works for every ticker and on any folder of files laid
   out like the firm's; an unknown ticker raises `ValueError`. Nothing you are given is changed.

## How it will be assessed

Each part is an independent assessment: three hint levels, hidden cases, no solution to reveal. Hidden cases
include deliveries of the files with a figure broken on purpose, a price file that ends before the latest
accounts were published, and companies chosen because they are awkward: banks, insurers, loss-makers,
companies with write-downs and companies with negative EBITDA. From part 2 onwards the starter includes the
reference solution to the earlier parts.

## What the pack is for

The pack makes every company readable in the same way in a few minutes. It does not say whether a company
is a good investment. Ratios describe last year; peers can all be wrong together; a flag is a question, not
an answer. The questions at the end of part 3 ask what the pack does and does not show.

T.H.
