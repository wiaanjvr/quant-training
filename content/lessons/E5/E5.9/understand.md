# Reliability, deployment and monitoring

Vale & Harrow is building **AI release control** because a full release has a supported-claim rate above its threshold must not disappear behind fluent output. For AI release control, the practical question is not whether a model can describe the work. For AI release control, the firm must repeat
the tested decision, expose missing evidence and name the human owner of any consequential next step.

## The mechanism in executable form

A release strategy changes traffic only while quality and operating signals remain inside explicit limits.

```python
def release_action(mode, failed_checks, incident):
    if incident:
        return "incident"
    if mode in {"canary", "full"} and failed_checks:
        return "rollback"
    return "hold" if mode == "shadow" else "advance"
```

Shadow compares versions without exposing output. A canary exposes a small cohort and advances only if quality, unsupported claims, unit cost and latency pass. The rollback operation changes a release pointer to the prior stable version; it does not edit a live prompt. A critical incident transfers ownership to the incident commander and degrades to a retrieval-only notice.

The Master task maps each failed metric to a runbook, reports a rollback pointer and forces exposure to zero. Monitoring is not only model quality: client-data exposure, provider health, unsupported claims and cost all participate. Safe degradation can be an honest temporary refusal rather than a less reliable answer.

## How the firm applies this mechanism

Ai release control moves a local AI feature into an operating service. For AI release control, the service boundary is expressed as an SLO, a policy decision and a replayable record. The AI release control run must still be diagnosable when the provider, trace, evaluator or release version changes. For AI release control, a useful success path is one branch beside timeout, denial, privacy rejection and rollback. The decisive rule is to advance, hold or rollback from explicit quality, cost, latency and incident signals. For AI release control, that sentence is deliberately operational: it names the state or value
that must be checked before the output can advance.

## A failure to inject, not ignore

Consider this case in a test fixture: **A full release has a supported-claim rate above its threshold**. The expected outcome is **Restore the previous release pointer**. For AI release control, the fixture should fail if an implementation returns a default success, hides the exception, or carries on
with an unrelated record. For this AI release control case, capture the minimum metadata needed to reproduce it, but not the private payload.
The exact AI release control test value `0` belongs in the
fixture or policy configuration, so a changed threshold is reviewed instead of being rediscovered in prose.

The AI release control record connects feature and purpose to measured latency, cost, version, policy outcome and privacy-safe identifiers. For AI release control, do not log a raw client prompt merely because an incident might one day be easier to debug. The retained evidence for AI release control should be sufficient to replay the control without duplicating the sensitive content it guarded.

## The Master decision in this lesson

Control a staged AI release in `assess_e5_9(release)`. Input contains `version`, `previous_version`,
`mode` (`shadow`, `canary`, `full`), `exposure_percent`, `checks`, `thresholds` and `incident`. Each check has
`name`, `value` and `higher_is_better`; each threshold map uses 0.90 quality, 0.02 unsupported-claim, USD 0.80 unit
cost and 5000 ms latency. Decide `advance` when the mode passes, `hold` in shadow, `rollback` for a failed canary or
full release, and `incident` for a live critical incident. Return `action`, `failed_checks`, `release_pointer`,
`degraded_mode`, `exposure_percent`, `owner` and `runbook_ids`. A rollback points to the previous version. `owner` is
`release_manager` unless an incident requires `incident_commander`.

In the AI release control task, first validate the typed input. Then apply the AI release control mechanism, rather than a universal
average or quality score. For AI release control, return fields that expose the result, exception, provenance and decision boundary.
The expected AI release control success and failure are both useful evidence for the named review.

## Review discipline and limits

The checks for AI release control include a normal route, an exact boundary, a denied or conflicting route, a malformed type and
input preservation. For AI release control, this combination prevents the central example from concealing caller mutation,
boolean coercion or an altered identifier. In AI release control, deterministic ordering lets another engineer compare the
trace or rerun the fixture.

## The professional boundary

The most consequential limit in AI release control is that the mechanism sees only the supplied records and policy version.
A firm reviewing AI release control must sample real outcomes, review exceptions and convert significant failures into regression
fixtures. A historical AI release control pass or successful fixture is research and operating evidence for this workflow, not a forecast,
suitability determination, client recommendation or execution instruction. The correct standard is a service that
exposes uncertainty, limits harm, fails safely and leaves AI release control evidence that another engineer or analyst can replay.
