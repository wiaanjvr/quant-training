# Financial document extraction

The extraction project turns filing pages and tables into typed financial records that an analyst can reconcile
and query. It is evaluated on units, periods and source location, not on whether its JSON resembles a financial
statement. A value without a page and a period is not useful evidence.

## Typed extraction boundary

For each field, store company id, reporting period, measure, value, currency, scale, page, table or paragraph id,
confidence and whether the figure was reported or derived. `source_kind` prevents a model-generated subtotal
from being mistaken for a reported line. A period must be compatible with the requested filing.

```python
def scale_field(value, source_scale, target_scale):
    factors = {"units": 1, "thousands": 1_000, "millions": 1_000_000}
    return value * factors[source_scale] / factors[target_scale]
```

Apply scale conversion before accounting checks. The project never converts by guessing from the size of the
number. A table that labels values `GBP '000` produces a declared thousands scale; a model statement that labels
it millions is a contract exception.

## Reconciliation and exceptions

Check assets equals liabilities plus equity within the approved tolerance. Recompute free cash flow from operating
cash flow and capex, and mark a zero revenue denominator rather than creating a margin. Cross-table values such
as cash, debt and net interest should agree on period and sign. If they do not, preserve both source locations
and send the pair to review.

Inject missing page references, duplicate field names, non-finite amounts, a negative residual and an inconsistent
period. Duplicate names are ambiguous extraction, not last-writer-wins. A missing page and non-finite value do not
enter the research dataset. A residual is visible with its tolerance and is never rounded away by formatted prose.

## Evidence and review metrics

Report field coverage, exact source-location coverage, reconciliation pass rate, exception rate by table type,
mean extraction latency and analyst corrections. Hold out varied tables and restated filings. A high aggregate
number means little if every footnote or multi-currency table fails.

The deliverable includes the typed record set, a reconciliation report and an exception queue. It also records
which filing regions and table layouts were tested. A clean extraction supports further research; it does not say
whether the company is attractive, whether a client should hold it, or whether future cash flow will match the
reported period.

## Extraction workbench

The analyst workbench presents the source page beside the extracted table and a field-level status. `matched`
means the typed record was found and reconciled; `review` means a value or location is uncertain; `derived`
means the firm calculated it from verified fields. The status is never inferred from prose confidence.

For every challenged value, the reviewer can view the raw table cell, page image or approved text region, the
parser output and the accounting check. A correction changes the typed field and records actor, timestamp and
reason. The original extraction remains available for the audit. The parser does not overwrite the filed evidence.

Testing should include single-page statements, long footnotes, multi-column comparative periods, consolidated
and parent-company figures, restatements and values in parentheses. Parent and consolidated cash should not be
matched merely because both headings mention cash. Period and consolidation scope are part of the field key.

Measure source-location precision, field recall, unit correctness, identity reconciliation, correction time and
the number of values rejected as ambiguous. A parser with excellent recall but frequent false locations creates
expensive review work. The project decision names supported filing layouts and routes unsupported tables to a
documented manual path.

## Financial extraction hand-off

The final extraction contract tells downstream valuation, screening and memo systems which fields are verified
and which are review-only. Consumers must treat the exception queue as a hard dependency rather than silently
omitting a field. A valuation cannot receive provisional equity, revenue or cash flow simply because the
statement parser produced a number.

The signed hand-off records filing version, parser version, approved correction count, unresolved table types and
review owner. If a restatement arrives, the same pipeline produces a new revision and flags dependent research
that used the earlier figures. The old values remain audit evidence but cease to be current. This revision path
is part of extraction quality, not an optional archive feature.

For the final demonstration, compare a normal annual table, a restated period and a scale-mismatched table. The
first can reach downstream research, the restatement requires version reconciliation, and the scale mismatch
stops in the exception queue. This demonstrates data provenance rather than a generic confidence score.
