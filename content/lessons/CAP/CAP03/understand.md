# Briefing: the factor investing research platform

**From:** Eleanor Vale, Managing Partner and CIO  
**For:** the Quant Corner  
**Requested by:** the investment committee

## Why the platform exists

Vale & Harrow has received a consultant's demonstration of a stock-selection factor. The consultant reports
that cheap, founder-owned companies earned about four percentage points more a year than the rest of the
universe. The file contains only companies that trade today. Annual filings are dated at their year ends,
months before the report was published. The portfolios are gross of spreads, commissions and impact. The
consultant can remember the winning screen but cannot produce a list of the versions tried.

The investment committee does not need another polished backtest. It needs a research platform that can take
an economic hypothesis from an initial protocol to a report another analyst can rerun. The first deliverable
is therefore a record of the question, not a portfolio.

## The fixed business question

The committee asks whether published information about a founding family's continuing stake contains
next-month information beyond characteristics the firm already owns. The platform will test three related
encodings of that one idea: a winsorised ownership stake, a within-sector standardised ownership score, and a
within-sector percentile rank. The sector score is the primary test. The other two are declared robustness
versions, so the familywise search contains exactly three tests. No fourth version may be introduced after a
result has been seen without being labelled exploratory and requiring new data.

The null for each signal is a mean information coefficient of zero. The platform uses a two-sided test at
$\alpha = 0.05$. Any factor-spanning alpha is also tested two-sided. Holm's procedure accounts for the three
declared p-values. The protocol fixes the first 53 formation months for development and the final 12 for one
holdout. The holdout is not a place to retune a signal, threshold, cost model or selection rule.

## The data contract

The study is monthly and in USD. A formation date is a month end. A target decided on that date earns the
return of the next month. The universe contains every company that was listed on the formation date and had a
point-in-time market capitalisation. Companies that delisted later remain in their historical months, and the
month in which their listing ends includes the firm definition's delisting return.

All filings are joined in the version known on the formation date. The latest published version of a quarter
replaces an older version only from its publication date. A quarter never enters before publication, and an
old quarter restated later does not displace a newer quarter. Founder information follows the same principle:
the row must have been published, then the latest effective row is in force. Missing founder information is
unknown, not zero.

The earlier parts receive the reviewed clean monthly panel so a defect in one release cannot block the next.
The final release rebuilds that panel from the raw `screening.db` under the rules above, then joins the
founder observations point in time. It proves that the historical companies remain present and keeps the next
return separate from every signal feature. The `v1/research` vendor files may be examined as cautionary
examples, but they are not the source of a compliant universe or of filing values.

## The four releases

### Part 1: protocol and data

Write the research protocol before reading a result. Build and audit one point-in-time dataset with a stable
column set, a documented universe and deterministic row order. A signal value must not change when later
founder rows are added to the input. The historical panel must retain all 142 companies that later delisted.

### Part 2: signals and spanning

Build the three ownership encodings exactly once in a reusable library. Evaluate each on point-in-time,
next-month returns. Build each into the firm's 2-by-3 size and characteristic factor. Span that factor on the
firm's `MKT_RF`, `SMB`, `HML`, `QUAL` and `MOM` library with Newey-West inference, then apply Holm's procedure
across the three preregistered factor tests. A raw historical premium is not enough: the question is whether
anything remains after the known factors.

### Part 3: costs and validation

Build fully invested, monthly-rebalanced quintile portfolios and an equal-weighted universe benchmark. Apply
the dealing desk's commission, half spread and square-root market-impact model at a stated USD 25 million
portfolio size. Cost every candidate and the benchmark from their own trades.

Use rolling 24-month development windows and six-month test windows. Preserve the dependence between the three
candidate series in a shared-row permutation test. A locked final 12-month holdout is selected once from the
first 53 months and examined last. The code must return the same statistics from the same raw files and seed.

### Part 4: the reproducible report

Run the complete study with one command. The run writes the protocol, the final point-in-time dataset, the
audit, and `report.md`. The report must contain **Hypothesis**, **Data and point in time**, **Method**,
**Results**, **Limitations** and **Reproducibility**. It must state the universe, the exact number of variations,
the point estimates, the uncertainty, costs, walk-forward result, permutation p-value, factor-spanning result
and holdout result.

The final report must make a firm distinction between in-sample, temporal validation and holdout figures. It
must not call a historical, permuted or simulated Sharpe ratio a forecast. It must not recommend a purchase.

## How the committee will assess it

The parts are independent of your earlier designs, but each later starter carries the reviewed functions it
needs. Behaviour matters, not a particular coding style. Hidden cases change publication dates, filing-order
ties, sector sizes, missing data, target dates and synthetic factor histories. They test the rules in the
brief, including errors and edge cases, rather than a lucky figure on the supplied sample.

The committee will ask four questions:

1. Could the firm have known every signal and weight on its decision date?
2. Does the factor add evidence beyond market, size, value, quality and momentum exposures?
3. Would trading and selecting across several definitions consume the apparent edge?
4. Can another analyst rerun the study from the frozen inputs and read the same honest limitations?

## The conclusion this platform is designed to permit

A protocol does not make a weak hypothesis true. Point-in-time data remove preventable bias, not uncertainty.
Costs turn a paper return into an implementable estimate, not a promised capacity. A spanning test can reject
novelty for this sample without proving the factor has no premium. A positive locked holdout is one short path,
not a future return distribution.

The platform succeeds when those statements remain visible beside the numbers. It is a research instrument for
Vale & Harrow's fundamental process. It is not an autonomous investment decision.
