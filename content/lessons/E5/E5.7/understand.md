# Data privacy and guardrails

Vale & Harrow is building **PII minimisation** because an ai provider is outside the approved residency regions must not disappear behind fluent output. For PII minimisation, the practical question is not whether a model can describe the work. For PII minimisation, the firm must repeat
the tested decision, expose missing evidence and name the human owner of any consequential next step.

## The mechanism in executable form

Privacy starts before redaction: the provider request should not contain fields the task never needed.

```python
def minimise(record, required_fields):
    minimised = {key: record[key]
                 for key in required_fields if key in record}
    return minimised, sorted(set(record) - minimised.keys())
```

This compact dictionary still may need exact personal labels replaced. More importantly, account identifiers that are absent from `required_fields` never leave the firm. Region is a hard provider-routing control. Seven days is the default trace retention; an exception requires a named audit owner.

The Master task separates region denial, client-report approval and extended retention. A denied region returns no minimised private record, while a permitted research task exposes only the requested values and records removed fields and redactions. Policy guardrails prepare research or regulated communication for review; they cannot make the resulting wording suitable or advisory.

## How the firm applies this mechanism

Pii minimisation moves a local AI feature into an operating service. For PII minimisation, the service boundary is expressed as an SLO, a policy decision and a replayable record. The PII minimisation run must still be diagnosable when the provider, trace, evaluator or release version changes. For PII minimisation, a useful success path is one branch beside timeout, denial, privacy rejection and rollback. The decisive rule is to remove unnecessary fields before redaction, provider routing and retention. For PII minimisation, that sentence is deliberately operational: it names the state or value
that must be checked before the output can advance.

## A failure to inject, not ignore

Consider this case in a test fixture: **An AI provider is outside the approved residency regions**. The expected outcome is **Return no private minimised record**. For PII minimisation, the fixture should fail if an implementation returns a default success, hides the exception, or carries on
with an unrelated record. For this PII minimisation case, capture the minimum metadata needed to reproduce it, but not the private payload.
The exact PII minimisation test value `7` belongs in the
fixture or policy configuration, so a changed threshold is reviewed instead of being rediscovered in prose.

The PII minimisation record connects feature and purpose to measured latency, cost, version, policy outcome and privacy-safe identifiers. For PII minimisation, do not log a raw client prompt merely because an incident might one day be easier to debug. The retained evidence for PII minimisation should be sufficient to replay the control without duplicating the sensitive content it guarded.

## The Master decision in this lesson

Implement the private-data minimiser in `assess_e5_7(payload)`. Input has `purpose`, `region`,
`provider_regions`, `record`, `required_fields`, `labels`, `retention_days` and `approval_owner`. Record fields
include personal and business values. Return only required fields that exist, after replacing exact label values with
`[REDACTED]`; do not copy extra fields. A denied region blocks. Retention above 7 days requires an approval owner for
`audit`. `purpose` must be `research` or `client_report`; client-report communication requires an approval owner
always. Return `allowed`, `minimised_record`, `removed_fields`, `redactions`, `region`, `retention_days`,
`policy_reason` and `requires_human`. The function may prepare regulated work, never issue advice.

In the PII minimisation task, first validate the typed input. Then apply the PII minimisation mechanism, rather than a universal
average or quality score. For PII minimisation, return fields that expose the result, exception, provenance and decision boundary.
The expected PII minimisation success and failure are both useful evidence for the named review.

## Review discipline and limits

The checks for PII minimisation include a normal route, an exact boundary, a denied or conflicting route, a malformed type and
input preservation. For PII minimisation, this combination prevents the central example from concealing caller mutation,
boolean coercion or an altered identifier. In PII minimisation, deterministic ordering lets another engineer compare the
trace or rerun the fixture.

## The professional boundary

The most consequential limit in PII minimisation is that the mechanism sees only the supplied records and policy version.
A firm reviewing PII minimisation must sample real outcomes, review exceptions and convert significant failures into regression
fixtures. A historical PII minimisation pass or successful fixture is research and operating evidence for this workflow, not a forecast,
suitability determination, client recommendation or execution instruction. The correct standard is a service that
exposes uncertainty, limits harm, fails safely and leaves PII minimisation evidence that another engineer or analyst can replay.
