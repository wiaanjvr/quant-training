# Hallucination management

Vale & Harrow is building **claim and numeric verification** because the cited filing has the correct figure for last year, not the draft's as-of date must not disappear behind fluent output. For claim and numeric verification, the practical question is not whether a model can describe the work. For claim and numeric verification, the firm must repeat
the tested decision, expose missing evidence and name the human owner of any consequential next step.

## The mechanism in executable form

Hallucination management is strongest when a generated sentence becomes a claim with a named evidence key and verifiable value.

```python
def verify_claim(claim, evidence):
    if not evidence["verified"]:
        return "unsupported"
    if claim["as_of"] > evidence["valid_through"]:
        return "stale"
    if claim["type"] == "numeric" and claim["value"] != evidence["value"]:
        return "mismatch"
    return "verified"
```

This verifier does not ask another model whether the draft sounds right. It recomputes the number from the evidence record and checks the period boundary. A citation to the right filing is still stale if the draft asks it to support a later date. Unverified evidence is not rescued by fluent wording.

The Master task returns safe claims and separate mismatch, stale and unsupported queues. It deliberately leaves currency, period and source visible in the evidence even though the draft does not receive authority to reinterpret them. Verification can reject invented support; it cannot turn a historical statistic into a future investment claim.

## How the firm applies this mechanism

Claim and numeric verification moves a local AI feature into an operating service. For claim and numeric verification, the service boundary is expressed as an SLO, a policy decision and a replayable record. The claim and numeric verification run must still be diagnosable when the provider, trace, evaluator or release version changes. For claim and numeric verification, a useful success path is one branch beside timeout, denial, privacy rejection and rollback. The decisive rule is to recompute numeric claims and bind every statement to dated verified evidence. For claim and numeric verification, that sentence is deliberately operational: it names the state or value
that must be checked before the output can advance.

## A failure to inject, not ignore

Consider this case in a test fixture: **The cited filing has the correct figure for last year, not the draft's as-of date**. The expected outcome is **Mark it stale and route it to review**. For claim and numeric verification, the fixture should fail if an implementation returns a default success, hides the exception, or carries on
with an unrelated record. For this claim and numeric verification case, capture the minimum metadata needed to reproduce it, but not the private payload.
The exact claim and numeric verification test value `0` belongs in the
fixture or policy configuration, so a changed threshold is reviewed instead of being rediscovered in prose.

The claim and numeric verification record connects feature and purpose to measured latency, cost, version, policy outcome and privacy-safe identifiers. For claim and numeric verification, do not log a raw client prompt merely because an incident might one day be easier to debug. The retained evidence for claim and numeric verification should be sufficient to replay the control without duplicating the sensitive content it guarded.

## The Master decision in this lesson

Eleanor asks the production verifier to check a drafted note, not rewrite it. Implement
`assess_e5_5(draft)`. It contains `claims` and `evidence`, each a list. A claim has `id`, `type` (`numeric` or
`text`), `text`, `value`, `evidence_id` and `as_of`. Evidence has `id`, `value`, `text`, `currency`, `period`,
`valid_through` and `verified`. For numeric claims, value must equal evidence value and the claim `as_of` must not be
after `valid_through`. Text claims require their evidence id and non-empty `text`; `verified` must be true for both.
Return `verified`, `unsupported_ids`, `mismatches`, `stale_ids`, `requires_human` and `safe_claim_ids`. The function
never calculates an investment interpretation and never replaces a mismatch with generated prose.

In the claim and numeric verification task, first validate the typed input. Then apply the claim and numeric verification mechanism, rather than a universal
average or quality score. For claim and numeric verification, return fields that expose the result, exception, provenance and decision boundary.
The expected claim and numeric verification success and failure are both useful evidence for the named review.

## Review discipline and limits

The checks for claim and numeric verification include a normal route, an exact boundary, a denied or conflicting route, a malformed type and
input preservation. For claim and numeric verification, this combination prevents the central example from concealing caller mutation,
boolean coercion or an altered identifier. In claim and numeric verification, deterministic ordering lets another engineer compare the
trace or rerun the fixture.

## The professional boundary

The most consequential limit in claim and numeric verification is that the mechanism sees only the supplied records and policy version.
A firm reviewing claim and numeric verification must sample real outcomes, review exceptions and convert significant failures into regression
fixtures. A historical claim and numeric verification pass or successful fixture is research and operating evidence for this workflow, not a forecast,
suitability determination, client recommendation or execution instruction. The correct standard is a service that
exposes uncertainty, limits harm, fails safely and leaves claim and numeric verification evidence that another engineer or analyst can replay.
