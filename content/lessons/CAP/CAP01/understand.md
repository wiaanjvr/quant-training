# Briefing: the equity screening engine

**From:** Tobias Harrow, Head of Research
**For:** the Quant Corner
**Requested by:** the investment committee, with Eleanor Vale's agreement

## The problem

Research still screens by hand. An analyst exports a spreadsheet, filters a few columns, sorts by whatever
seems sensible that week and pastes the top of the list into the committee pack. Last quarter's shortlist
cannot be made again: nobody wrote down the criteria, several of the figures behind it have since been
restated, and two of the companies have been delisted.

The committee wants an engine that:

1. ranks every investable company on **any combination of fundamental criteria** an analyst writes down,
   absolute ("P/E at most 20") or **sector-relative** ("cheaper than its sector average");
2. runs **as of any past date**, on what the firm knew that day and nothing it learned later;
3. compares companies that report in **four currencies** in **one**;
4. **explains every inclusion and every exclusion**, rule by rule;
5. gives **the same answer tomorrow that it gave today** from the same criteria file.

## The data

Data Engineering has loaded the vendor's quarterly feed into the research database. Your workspace holds
it as `screening.db` (SQLite, about 10 MB):

| Table | Rows | What it holds |
|---|---|---|
| `companies` | 2,000 | `company_id` (the firm's own number), `ticker`, `name`, `sector`, `listing_currency`, `reporting_currency`, `listed_on`, `delisted_on` |
| `filings` | 43,808 | one row per filing: `company_id`, `fiscal_year`, `fiscal_quarter`, `period_end`, `published_on`, and nine figures |
| `prices` | 131,779 | `company_id`, `date`, `close`: each month's last business day while listed, plus the listing day and the last trading day |
| `fx_rates` | 4,563 | `date`, `currency`, `usd_per_unit`: US dollars per unit of EUR, GBP and ZAR on every business day from 1 January 2021 |

The nine figures are five **flows for the quarter alone** (`revenue_m`, `ebitda_m`, `net_income_m`,
`free_cash_flow_m`, `dividends_m`, the dividends paid) and four **balances at the quarter end**
(`total_equity_m`, `total_debt_m`, `cash_m`, `shares_m`). Money is in millions of the company's **reporting
currency**; `shares_m` is millions of shares; a close is in units of the **listing currency** per share.
Sixty-six companies, mostly miners and energy companies listed in London, Frankfurt or Johannesburg, report
in US dollars while their shares trade in another currency. Fiscal years end on 31 December. The feed was
delivered on 30 October 2026 and holds every filing published on or before that day.

**Publication dates.** Each filing carries the day it was published, which is the day the firm could first
have known it. Until now the firm has used a convention for annual accounts (FY $t$ known from 1 March of
year $t + 1$) because the annual figures had no dates. This feed has real dates, so the engine uses them:
the convention was a stand-in for exactly this information, and a stand-in that is two months wrong for some
companies would let the engine use figures nobody yet had.

**What the feed contains.** Plan for all of it:

| | |
|---|---|
| Restatements | 1,165 quarters were corrected by a later filing for the same quarter; 93 were corrected twice. The original row is never changed: a correction is a new row with a later `published_on` |
| Missing figures | NULL wherever a figure was not reported: about 850 free cash flows, 400 dividends, 280 cash balances, and smaller numbers of everything else. Financials do not report EBITDA at all |
| Negative values | 3,114 filings report a loss for the quarter, many negative EBITDA or free cash flow, 921 negative equity, and 131 no revenue at all |
| Late and missing quarters | 402 filings arrived 45 to 140 days later than the company usually publishes, 204 after the following quarter's filing (most of them late ones), and 32 quarters were never filed |
| Delistings | 142 companies were delisted during the period (taken over, failed or withdrawn). Their history stays in the database |
| New listings | 122 companies listed during the period, publishing up to eight earlier quarters in their prospectus on the listing day |

## What is to be built

| Part | Delivers | In one sentence |
|---|---|---|
| 1. Point in time | `add_pit_layer`, `known_filings`, `point_in_time` | A view in the research database that dates every version of every filing, and the company table as the firm knew it on any day. |
| 2. One currency | `snapshot` | Thirteen metrics for every company listed on the day, in the currency the analyst asks for, with every undefined value left undefined. |
| 3. The screen | `load_criteria`, `screen` | A declarative criteria file, absolute and sector-relative rules, a ranking, and an explanation of every rule for every company. |
| 4. Tests and guide | your `test_` functions, `explain`, `GUIDE` | Tests that catch the mistakes this engine invites, a plain-English explanation for any company, and a short guide for the analysts. |

Each part's brief is its specification. From part 2 onwards the starter code holds the reference solutions
to the earlier parts, so a design you regret in part 1 never blocks part 3. Every function takes an open
`sqlite3` connection, so it works on `screening.db` and on any small database of the same shape; the
workspace also holds `research_fixture.py`, which builds such databases in one call.

## Constraints

1. **About 2,000 companies and five years of quarterly fundamentals** containing missing, restated and
   negative values.
2. **A full screen completes in under two seconds** on the office workstation, from the open database to
   the ranked list and its explanation.
3. **No fundamental may be used before the date it was published.** A restated figure replaces the earlier
   one from the day the restatement was published, and not a day sooner.
4. **Companies report in four currencies and must be compared in one.**
5. **Every past screen must be reproducible from its stored criteria file.** The file names its own date,
   so nothing in the answer may depend on the day the engine happens to run, or on the order in which rows
   sit in a table.

## How it will be assessed

Each part is an independent assessment: three hint levels, hidden cases, no solution to reveal. Hidden
cases include small invented databases built to separate a right answer from a nearly right one, other
dates chosen either side of a publication, a restatement, a listing and a delisting, and criteria files you
have never seen, on which your engine is compared with the firm's reference implementation number for
number. Part 3 is timed on the full universe. Part 4 runs your tests against a correct engine and against
engines with deliberate faults.

## What this tool is for

A screen narrows two thousand companies to the few worth an analyst's week. It does not say that any of
them should be bought. Point-in-time data makes a past screen honest about what was known; it does not make
a backtest of the screen a forecast, and a reproducible answer is not thereby a correct one. A company at
the top of a screen is often there because something is wrong with it: a price that has collapsed makes
every yield look generous. The questions at the end of part 4 will ask what your output does and does not
show.

T.H.
