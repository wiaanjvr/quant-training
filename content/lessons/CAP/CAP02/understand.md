# Briefing: the fundamental company analysis system

**From:** Tobias Harrow, Head of Research
**For:** the Quant Corner
**Gate:** promotion to Junior Analyst

## The problem

Every analyst in Research keeps company models in a personal spreadsheet, and no two of them agree on how a
margin or a return on capital is defined. When two notes on the same company disagree, nobody can say whether
the companies differ or the spreadsheets do. Research wants **one system** that turns a company's raw
statements into the firm's standard analysis: checked figures, ratios, quality flags, a forecast and a
valuation range, the same way for every company.

And an analyst must be able to challenge any number in it. "Where does this come from?" must always have an
answer that ends at a line of the company's own filing.

## The delivery

Research has assembled a test delivery: the annual reports of forty companies, four from each sector, as they
were filed for FY2021 to FY2025.

| File | What it holds |
|---|---|
| `filings/<ticker>.csv` | every figure each annual report printed, one per row: `report` (the annual report, such as `FY2025`), `statement` (`income`, `balance` or `cash_flow`), `label` (the company's own wording), `fiscal_year` and `amount`. Money is in millions of the listing currency, per-share figures in the currency, shares in millions. Each report prints its own year and the year before as a comparative. |
| `chart_of_accounts.csv` | research's map from the labels it has seen to the template's fields. An empty `field` is a line research does not use. |
| `research_rules.py` | the firm's template (`TEMPLATE`), the cost lines (`COSTS`) and every identity the statements must satisfy (`IDENTITIES`), as data you can import |
| `manifest.json` | research's record of the problems it planted in this delivery to test the system. It is test data for your tests, never an input to the system itself. |
| `securities.csv`, `prices.csv`, `yield_curves.csv` | the security master (sector, currency, beta), daily closes to 30 October 2026 (from part 2) and government yield curves (from part 3) |

The firm's own data never had these problems; filings do:

- Every company has its own wording, some print one template line on two lines, and some print their costs as
  negative numbers. The template stores costs as positive amounts and cash outflows as negative ones.
- A company leaves out a line that is nil: a line a report does not print is zero for the years it presents.
- Comparatives are sometimes **restated**: the FY2025 report may print a different FY2024 figure from the one
  the FY2024 report printed.
- Now and then a figure is printed with the **wrong sign**.
- A few labels are not in the chart yet.

An annual report for FY t is published on 1 March of t + 1, and on any date the firm knows only what had been
published by then.

## Research's definitions

These are the definitions of C2 and C3, fixed once so that nobody argues about them again. Money is in millions.

| Term | Definition |
|---|---|
| net debt | short-term debt + long-term debt - cash (negative when the company holds net cash) |
| net working capital (NWC) | receivables + inventory - payables |
| free cash flow (FCF) | operating cash flow + capital expenditure + capitalised development (both negative) |
| underlying EBITDA | EBITDA - other operating income |
| underlying operating profit | operating profit + impairment - other operating income |
| underlying net income | net income + (impairment - other operating income) x (1 - 0.25): one-off items carry research's standard 25% tax |
| normalised tax rate | the median of tax expense / pre-tax income over the years with a pre-tax profit; 0 if there are none |
| market capitalisation | the close x year-end shares; enterprise value = market capitalisation + net debt |

Banks and insurers (sector Financials) use a simplified template: no cost of sales, receivables, inventory or
payables, and an EBITDA, interest line, debt and free cash flow that are modelling quantities. Every measure
that rests on them is undefined for Financials.

## What is to be built

| Part | Delivers | In one sentence |
|---|---|---|
| 1. Checked figures | `load_company` | Any company's filings in the firm's template as known on any date, every identity tested, every problem reported, every figure traced to its lines. |
| 2. Analytics | `ratios`, `peer_table`, `quality_review` | The firm's ratios with one-off items taken out, every company's multiples on any date, and the earnings-quality problems a committee should hear about. |
| 3. Valuation | `cost_of_capital`, `forecast`, `value_company` | A driver-based forecast feeding a discounted cash flow and a comparables cross-check, presented as a range with its sensitivities. |
| 4. The pack | `analysis_pack`, `build_packs`, tests and `FINDINGS` | One pack per company with every published figure traced to source lines, forty of them in under a minute. |

## Constraints

1. **Surface, never hide.** A problem in the filings is reported with the line it was found on. A figure is
   corrected only when the evidence singles it out, and the correction is reported. An identity that still
   fails is reported, and no figure is adjusted to make it hold.
2. **Traceable.** Every figure in the pack names the source lines it was computed from.
3. **A range, never a point.** Valuations are shown with their sensitivities.
4. **Point in time.** An analysis on a date uses only what had been published by that date.
5. **Undefined is not a number.** A ratio whose denominator is zero, negative or missing is `NaN`.
6. **Forty packs in under a minute.**

## How it will be assessed

Each part is an independent assessment: three hint levels, hidden cases, and no solution to reveal. Hidden
cases include deliveries you have not seen: other companies with problems planted in other places, labels
nobody has mapped, and breaks that no sign explains. From part 2 onwards the starter includes research's
reference solution to the earlier parts, so that you are never blocked by your own earlier design; you may
keep yours instead. Part 4's findings are checked against your own packs; its free text is checked for
presence and length only.

## What the system is for

It makes every company readable in the same way and every number challengeable. It does not say whether a
company is a good investment. Identities that hold prove that the figures agree with each other, not that
they are true; a flag is a question for the company, not a verdict; and a valuation range is a statement
about assumptions, not about next year's share price.

T.H.
