# Briefing: the Harrow valuation memo

**From:** Tobias Harrow, Head of Research
**For:** the Research desk
**Requested by:** the investment committee, Thursday

## The problem

On Thursday I am proposing Wren Health (WRH) to the investment committee as a new holding for the families'
equity portfolios. Wren runs clinics and diagnostic laboratories in the United States; it lists in US dollars,
and its shares closed at USD 72.85 on 30 October 2026.

Eleanor has asked for a second valuation beside mine, built independently and to the firm's standard: from
the cash Wren will generate, cross-checked against comparable companies, and stated as a range with the
assumptions most likely to make it wrong. She has also said that she will not read a fair value quoted to the
cent.

## The sources

| Source | What it holds |
|---|---|
| `securities.csv`, `prices.csv` | the firm's security master (with each company's beta) and daily closes |
| `income_statement.csv`, `balance_sheet.csv`, `fundamentals.csv` | statements for every company, FY2021 to FY2025 |
| `yield_curves.csv` | government yields by currency and tenor |
| `wren_notes_fy2025.json` | what Wren's statements do not show separately: leases, the minority partner, the associate, management options, and a note on an acquisition |

## The house rules

Everything below has been agreed in this module; it is restated so that nobody argues about it on Thursday.

- **Dates.** Market inputs are taken on 30 October 2026. FY2025 is the latest year the firm knows, published on
  1 March 2026. By the firm's convention FY2025 is year 0 and the forecast years are FY2026 to FY2030, with cash
  flows at year ends and annual discounting. That the price is ten months later than the balance sheet is a
  simplification the committee accepts.
- **Cost of capital.** The risk-free rate is the 10-year government yield in the company's currency, converted
  to annual effective (coupons twice a year, once for EUR). Beta is the firm's, from `securities.csv`. The
  equity risk premium is 5%. Companies without bonds of their own take the house credit spread for their
  interest cover (operating profit over interest expense): 1.35 points at 6.5 times or more, 1.65 from 4 to
  6.5, 3.40 from 2 to 4, and 4.80 below 2, added to the quoted 10-year yield before converting. The tax rate is
  the fiscal year's effective rate, zero when there is no pre-tax profit. Weights are market values: equity at
  the close times year-end shares; debt at book, borrowings plus lease liabilities.
- **Cash flows.** Free cash flow to the firm is built from EBITDA, so it is before lease payments: operating
  profit after tax, plus depreciation and amortisation, less capital spending and the increase in net working
  capital (receivables plus inventory less payables).
- **Terminal value.** Perpetuity growth on the final year's FCFF, at a rate below the risk-free rate.
- **The bridge.** Every claim counted once and consistently with the cash flows. Options dilute by the
  treasury-stock method at the market price.
- **Comparables.** Same sector, positive EBITDA and earnings, not the target; medians; enterprise value
  defined the same way for everyone.
- **Randomness.** One generator, seeded `20261201`; functions take `rng` and draw only from it.

## What is to be built

| Part | Delivers | In one sentence |
|---|---|---|
| 1. Cost of capital and the DCF | two functions | Wren's WACC from the data by the house rules, and a DCF that reports its own terminal-value sanity figures. |
| 2. Bridge and cross-check | two functions | From enterprise value to value per diluted share, and the price that Wren's peers imply. |
| 3. Range and memo | two functions and `FINDINGS` | The drivers ranked, the scenarios valued, a Monte Carlo range, and the memo's findings in a form the committee can check. |

## Tobias's base case for Wren

| Driver | FY2026 | FY2027 | FY2028 | FY2029 | FY2030 |
|---|---|---|---|---|---|
| Revenue growth | 7.0% | 6.5% | 6.0% | 5.0% | 4.0% |

EBITDA margin 22.8%, depreciation and amortisation 5.0% of revenue, capital spending 5.5% of revenue, net
working capital 12.4% of revenue, tax at the FY2025 effective rate, terminal growth 3.0%.

## Constraints

1. **Generic where it says so.** Parts 1 and 2 are written for any company and any set of drivers. Hidden
   checks run them on companies, notes and years you have not seen.
2. **No look-ahead.** Nothing dated after 30 October 2026, and no fiscal year the firm did not have.
3. **Reproducible.** Every simulated figure in the memo must come back exactly from the seed.
4. **No false precision.** The memo states a range, rounded outwards, and a verdict in words.

## How it will be assessed

Each part is an independent assessment: three hint levels, hidden checks and no solution to reveal. From part 2
onwards the starter contains the reference solution to the earlier parts, so that you can build on it or keep
your own. Part 3's `FINDINGS` is checked against your own functions and against research's figures; its free
text is checked for presence and length only, and nobody will pretend otherwise.

## What this valuation is for

A range and its drivers are evidence for a committee's judgement, not a substitute for it. Nothing in this
memo is a forecast of Wren's share price, and nothing in it is advice to any family until the committee and
each family's adviser have applied it to that family's circumstances.
