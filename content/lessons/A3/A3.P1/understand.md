# Briefing: Screener v1

**From:** Tobias Harrow, Head of Research
**For:** the Quant Corner
**Requested by:** Research, with Eleanor Vale's agreement

## The problem

Screener v0 has done what it was built to do: every Monday it turns the custodian's sixty-line export into
a shortlist, and it has never let a loss-maker through as the cheapest share in the universe. Research has
now outgrown it, for three reasons.

1. **It trusts numbers it did not make.** v0 reads the custodian's P/E without knowing how it was computed,
   on which year's earnings, or what was done with a loss. The firm now holds its own statements and prices.
   Every multiple should be computed here, from figures we can inspect.
2. **It compares the incomparable.** A property company on 12 times earnings and a software company on 30
   are not one cheap and one dear: their sectors have always been priced apart, for reasons of growth,
   capital and debt. Analysts want each company measured against its own sector.
3. **It will not scale.** Lists of dicts and loops were fine for sixty names. Eleanor wants the universe
   widened to thousands, and an analyst who changes a threshold should see the answer at once: the whole
   universe ranked in under a second, on any combination of criteria.

## The data

Three files from the firm's market data, in your workspace:

| File | Rows | What it holds |
|---|---|---|
| `securities.csv` | 60 | `ticker`, `name`, `sector` (ten sectors of six), `currency`, `listed`, `beta` |
| `fundamentals.csv` | 300 | one row per company per fiscal year, 2021 to 2025: `revenue_m`, `ebitda_m`, `net_income_m`, `total_assets_m`, `total_equity_m`, `total_debt_m`, `free_cash_flow_m`, `shares_m`, `dividend_per_share` |
| `prices.csv` | 46,980 | `date`, `ticker`, `close`, `volume`: every business day from November 2023 to 30 October 2026 |

Statement figures are in millions of the company's listing currency (USD, GBP, EUR or ZAR), and prices are in
the same currency. That matters in one place only. A ratio of two figures in the same currency, such as a P/E,
can be compared across currencies; a market capitalisation cannot, since a rand is not a dollar. The data is
clean: the awkwardness in these files is in the businesses, not the formatting. Six companies made a loss in
FY2025, two had negative EBITDA, and six are banks, insurers and other financial companies, for which some multiples mean nothing.

## What is to be built

| Part | Delivers | In one sentence |
|---|---|---|
| 1. Universe | `build_universe` | Three files in; one row per security out, with every multiple computed and every meaningless one left undefined. |
| 2. Sector scores | `sector_zscores`, and tests | Each metric winsorised across the universe and standardised within each sector, pinned down by tests of your own. |
| 3. Screen | `screen`, `plot_scores` | Any combination of criteria, a composite sector-relative score, a fully specified order, fast enough for fifty thousand companies, and a chart for the terminal. |

## Constraints

1. **Undefined is not a number.** A loss-maker has no P/E. It must never pass a `max_pe` test, never be
   ranked on P/E, and never appear as an infinity or a negative multiple. In pandas, undefined is `NaN`.
2. **Nothing dropped, nothing invented.** Every security appears exactly once in the universe, with what is
   known about it. No function may alter the data it is given.
3. **Same input, same output.** Every ordering is fully specified, including ties and undefined values, so
   that two analysts running the same screen get the same list in the same order.
4. **Units stated.** Yields and returns on equity are decimals; multiples are plain ratios; scores are in
   standard deviations from the sector average.
5. **Columns, not rows.** pandas and NumPy throughout. v0's loops are the benchmark you must agree with and
   beat, not the method.

## How it will be assessed

Each part is an independent assessment: three hint levels, hidden cases, and no solution to reveal. Hidden
cases include deliveries of the files other than the real ones, small invented universes built to separate a
right answer from a nearly right one, and an invented universe of fifty thousand companies on which your
screen is compared with the v0 loops, position by position, and timed against them.

From part 2 onwards the starter code includes the reference solution to the earlier parts, so you can build
on it or keep your own.

## What this tool is for

A screen narrows a universe to the companies worth an analyst's week. It does not say that any of them
should be bought. Its numbers are one year's accounts and one day's prices, of companies that happen to be
listed today; a sector-relative score adds a judgement about which comparisons are fair, and that judgement
can be wrong too. Keep that in mind when the ranking looks convincing: the questions at the end of part 3
will ask what your output does and does not show.

T.H.
