# Evaluation in production

Vale & Harrow is building **production evaluation** because a poor long-document slice is hidden by a good aggregate rate must not disappear behind fluent output. For production evaluation, the practical question is not whether a model can describe the work. For production evaluation, the firm must repeat
the tested decision, expose missing evidence and name the human owner of any consequential next step.

## The mechanism in executable form

Production evaluation has two gates: offline release tests and carefully sampled live review. Neither is represented by a single average.

```python
def slice_rates(cases):
    groups = {}
    for case in cases:
        groups.setdefault(case["slice"], []).append(case["passed"])
    return {name: sum(results) / len(results)
            for name, results in groups.items()}
```

A high total can hide a long-document or multi-currency failure. Critical cases and unverified sources are invariants rather than points in the average. An online sample requires privacy review before an annotator sees it. A user correction becomes a de-identified fixture with an id and source boundary, not an immediate prompt edit.

The Master evaluator returns all slice rates, critical and privacy failures, the regression from baseline and the review-derived fixtures. It releases only when overall quality, every slice, critical evidence and privacy checks pass. That separates a useful monitoring sample from an excuse to expose more private data.

## How the firm applies this mechanism

Production evaluation moves a local AI feature into an operating service. For production evaluation, the service boundary is expressed as an SLO, a policy decision and a replayable record. The production evaluation run must still be diagnosable when the provider, trace, evaluator or release version changes. For production evaluation, a useful success path is one branch beside timeout, denial, privacy rejection and rollback. The decisive rule is to release on overall, slice, critical, source and privacy gates. For production evaluation, that sentence is deliberately operational: it names the state or value
that must be checked before the output can advance.

## A failure to inject, not ignore

Consider this case in a test fixture: **A poor long-document slice is hidden by a good aggregate rate**. The expected outcome is **Block until the slice gate passes**. For production evaluation, the fixture should fail if an implementation returns a default success, hides the exception, or carries on
with an unrelated record. For this production evaluation case, capture the minimum metadata needed to reproduce it, but not the private payload.
The exact production evaluation test value `90` belongs in the
fixture or policy configuration, so a changed threshold is reviewed instead of being rediscovered in prose.

The production evaluation record connects feature and purpose to measured latency, cost, version, policy outcome and privacy-safe identifiers. For production evaluation, do not log a raw client prompt merely because an incident might one day be easier to debug. The retained evidence for production evaluation should be sufficient to replay the control without duplicating the sensitive content it guarded.

## The Master decision in this lesson

Implement production evaluation in `assess_e5_4(evaluation)`. It contains `cases`, `baseline_rate`,
`minimum_slice_rate`, `critical_slices` and `online_sampled`. Each case has `id`, `slice`, `passed`, `critical`,
`source_verified`, `feedback_id` and `privacy_reviewed`. A feedback-derived case requires privacy review. Compute each
slice's pass rate and the overall pass rate. Release only when overall rate is at least 0.90, every slice is at least
the minimum, all critical cases pass, every source is verified, and every online sample is privacy reviewed. Return
`release`, `overall_rate`, `slice_rates`, `critical_failures`, `privacy_failures`, `regression`,
`new_fixture_ids` and `reasons`. Use a deterministic sort in every returned list.

In the production evaluation task, first validate the typed input. Then apply the production evaluation mechanism, rather than a universal
average or quality score. For production evaluation, return fields that expose the result, exception, provenance and decision boundary.
The expected production evaluation success and failure are both useful evidence for the named review.

## Review discipline and limits

The checks for production evaluation include a normal route, an exact boundary, a denied or conflicting route, a malformed type and
input preservation. For production evaluation, this combination prevents the central example from concealing caller mutation,
boolean coercion or an altered identifier. In production evaluation, deterministic ordering lets another engineer compare the
trace or rerun the fixture.

## The professional boundary

The most consequential limit in production evaluation is that the mechanism sees only the supplied records and policy version.
A firm reviewing production evaluation must sample real outcomes, review exceptions and convert significant failures into regression
fixtures. A historical production evaluation pass or successful fixture is research and operating evidence for this workflow, not a forecast,
suitability determination, client recommendation or execution instruction. The correct standard is a service that
exposes uncertainty, limits harm, fails safely and leaves production evaluation evidence that another engineer or analyst can replay.
