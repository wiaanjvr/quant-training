# Briefing: the Brightwater dossier

**From:** Tobias Harrow, Head of Research
**For:** the Quant Corner
**Committee:** Thursday 12 March 2026

## The problem

Brightwater Software plc (BWS, listed in London, reporting in GBP) published its FY2025 accounts on
1 March 2026. On the firm's screen it has the fastest growth in the Technology sector in EBITDA, operating
profit, net income and earnings per share. Several of our families hold it, and the investment committee
will consider adding to the position on 12 March.

Its revenue grew 7.0%, fifth of the six companies in the sector. Profit cannot grow twice as fast as
revenue for ever without a reason: costs falling, a one-off, an accounting choice, or the share count. The
committee needs to know which, from the company's own filings, verified, before it decides.

## The files

`filings/` holds the extract of Brightwater's annual report:

| File | As it arrives |
|---|---|
| `income_statement.csv`, `balance_sheet.csv`, `cash_flow.csv` | three lines of title, a blank line, then a header row: an empty label, `Note`, and one column per year, newest first. Figures are in **GBP thousands**, with thousands separators; negatives are in brackets, as in `(1,340)`; a dash means zero. Section headings and blank rows carry no figures. Costs in the income statement are printed in brackets; the firm stores them as positive amounts. |
| `notes.txt` | extracts from the notes: revenue, the Ledgerline disposal, capitalised development, earnings per share and share counts, payables and buy-backs |

From part 2 the firm's own statements for every company, `securities.csv` and `prices.csv` are in your
workspace too, for the comparison with the sector.

## What is to be built

| Part | Delivers | In one sentence |
|---|---|---|
| 1. Parse and verify | a corrected `parse_statement`, and `verify` | Dev's parser fixed (it has three defects) and the parsed statements checked against the accounting identities. |
| 2. What the headlines hide | `headline_screen`, `dossier` | The sector's headline growth as the committee's screen saw it, and Brightwater's figures with the one-off, the capitalised costs and the working capital taken into account. |
| 3. The committee note | `restate_expensed`, `FINDINGS` | Brightwater as it would look if development were expensed, and the findings in a form the committee can read. |

## Definitions

Use these throughout, all on year-end balances and a 365-day year:

- **DSO** = trade receivables x 365 / revenue; **DPO** = trade and other payables x 365 / cost of sales.
  (A software company's cost of sales is small, so its DPO looks long; what matters is how it moves.)
- **Capitalisation rate** = capitalised development / (operating expenses + capitalised development): the
  share of development and operating spending that was put on the balance sheet instead of expensed.
- **Underlying EBITDA** = EBITDA - other operating income - capitalised development: EBITDA without the
  one-off gain, and with development treated as a cost, as it would be if it were expensed.
- Amounts are GBP millions unless stated; rates and growth are decimals.

## Constraints

1. **Verify before you analyse.** Every figure comes from the filings, parsed exactly to the thousand and
   checked against the identities that tie the three statements together.
2. **What was known on the day.** The committee's screen uses the latest accounts published by the date it is
   run: FY2025 for 12 March 2026, but FY2024 a fortnight earlier.
3. **Findings, not a recommendation.** Research reports what is true and what it means; the committee
   decides. The findings must reproduce from your own code.

## How it will be assessed

Each part is an independent assessment: three hint levels, hidden cases, and no solution to reveal. Hidden
cases include other companies' filings laid out differently, and statements that do not articulate. From
part 2 onwards the starter includes the reference solution to the earlier parts.

T.H.
