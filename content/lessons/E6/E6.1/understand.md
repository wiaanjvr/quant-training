# Financial statement extraction

Vale & Harrow is building **financial-statement extraction** because revenue is zero but operating profit is populated must not disappear behind fluent output. For financial-statement extraction, the practical question is not whether a model can describe the work. For financial-statement extraction, the firm must repeat
the tested decision, expose missing evidence and name the human owner of any consequential next step.

## The mechanism in executable form

Financial-statement extraction is an accounting reconciliation with locations, not a JSON formatting exercise.

```python
def reconcile(fields):
    assets = fields["assets"]
    liabilities = fields["liabilities"]
    equity = fields["equity"]
    residual = assets - liabilities - equity
    return residual, abs(residual) <= 0.01
```

Every value carries company, period, currency and unit outside the numeric helper. A page must exist in the filing source list. A confidence score describes extraction uncertainty; it does not repair a failed identity. Revenue at zero is an exception rather than a division input, while free cash flow is recomputed from operating cash flow and capex.

The Master task builds the review queue while preserving the source-attributed values. A missing field is a hard contract error; a non-zero balance residual, invalid page or weak location enters exceptions. The deliverable helps an analyst verify a filing. It is not evidence of the company's future cash flow or investment merit.

## How the firm applies this mechanism

Financial-statement extraction applies AI to a concrete private-wealth research artefact. For financial-statement extraction, the input remains tied to a company, client, source, period, unit and permission context. In financial-statement extraction, generated language may propose structure or prose, but deterministic values and verified records define the result. A polished financial-statement extraction note is never allowed to replace the data that a reviewer can inspect. The decisive rule is to reconcile typed values, units, pages and accounting identities. For financial-statement extraction, that sentence is deliberately operational: it names the state or value
that must be checked before the output can advance.

## A failure to inject, not ignore

Consider this case in a test fixture: **Revenue is zero but operating profit is populated**. The expected outcome is **Do not calculate an operating margin**. For financial-statement extraction, the fixture should fail if an implementation returns a default success, hides the exception, or carries on
with an unrelated record. For this financial-statement extraction case, capture the minimum metadata needed to reproduce it, but not the private payload.
The exact financial-statement extraction test value `0.01` belongs in the
fixture or policy configuration, so a changed threshold is reviewed instead of being rediscovered in prose.

The analyst-facing evidence for financial-statement extraction keeps source dates and units beside material claims. It distinguishes a computed financial-statement extraction historical value from a scenario or an interpretation, and it records what could not be verified. For financial-statement extraction, client scope is a hard partition. A useful financial-statement extraction finding for one family must not be reused in another family's report simply because the investment topic is similar.

## The Master decision in this lesson

Tobias has a filing extraction queue. Implement `assess_e6_1(extraction)`. It contains `company_id`,
`period`, `currency`, `unit`, `fields`, `source_pages` and `tolerance`. Each extracted field has `name`, `value`,
`confidence`, `page` and `source_kind` (`reported` or `derived`). Validate unique names, finite values, confidence from
0 to 1, and pages present in source_pages. Require assets, liabilities and equity; calculate
`balance_residual = assets - liabilities - equity`, and require operating_profit, revenue and cash_from_operations,
capex, so `margin = operating_profit / revenue` and `free_cash_flow = cash_from_operations - capex`. Return
`values`, `balance_residual`, `balanced`, `operating_margin`, `free_cash_flow`, `exceptions` and `review_required`.
The result is a source-attributed extraction, not a forecast.

In the financial-statement extraction task, first validate the typed input. Then apply the financial-statement extraction mechanism, rather than a universal
average or quality score. For financial-statement extraction, return fields that expose the result, exception, provenance and decision boundary.
The expected financial-statement extraction success and failure are both useful evidence for the named review.

## Review discipline and limits

The checks for financial-statement extraction include a normal route, an exact boundary, a denied or conflicting route, a malformed type and
input preservation. For financial-statement extraction, this combination prevents the central example from concealing caller mutation,
boolean coercion or an altered identifier. In financial-statement extraction, deterministic ordering lets another engineer compare the
trace or rerun the fixture.

## The professional boundary

The most consequential limit in financial-statement extraction is that the mechanism sees only the supplied records and policy version.
A firm reviewing financial-statement extraction must sample real outcomes, review exceptions and convert significant failures into regression
fixtures. A historical financial-statement extraction pass or successful fixture is research and operating evidence for this workflow, not a forecast,
suitability determination, client recommendation or execution instruction. The correct standard is a service that
exposes uncertainty, limits harm, fails safely and leaves financial-statement extraction evidence that another engineer or analyst can replay.
