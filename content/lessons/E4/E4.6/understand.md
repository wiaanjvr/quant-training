# Failure handling

Vale & Harrow is building **agent failure handling** because a write call times out and has no idempotency key must not disappear behind fluent output. For agent failure handling, the practical question is not whether a model can describe the work. For agent failure handling, the firm must repeat
the tested decision, expose missing evidence and name the human owner of any consequential next step.

## The mechanism in executable form

A timeout is not the same failure as permission denial. It is uncertain: the remote tool may have completed after the caller stopped waiting.

```python
def retry_policy(outcome, idempotent, attempts_used, max_attempts):
    if outcome == "success":
        return "accept"
    if outcome == "timeout":
        return "retry" if idempotent and attempts_used < max_attempts else "escalate"
    return "omit"
```

Only a timeout can be retried here, and only when a stable idempotency key permits reconciliation. Invalid arguments and denied access indicate a permanent defect. Repeating them cannot make the call valid. The retry budget is a count plus backoff, not `while True`.

Graceful degradation is a report contract. If the FX service remains unavailable, the research output names the missing conversion instead of copying a previous rate. The Master task classifies each operation into accepted, retry, escalate and omitted groups, then lists the incomplete components. That visible omission is the difference between a partial tool and a partial story presented as complete.

## How the firm applies this mechanism

Agent failure handling treats an agent as a controlled sequence of model proposals and deterministic actions. The decision space for agent failure handling is intentionally smaller than ordinary conversation. A planner working on agent failure handling may change the wording, but it cannot create a new tool, state transition or authority boundary. In agent failure handling, trace every model proposal to a validated result, and trace every tool result to the next agent state. The decisive rule is to distinguish timeout ambiguity, permanent errors and safe idempotent retry. For agent failure handling, that sentence is deliberately operational: it names the state or value
that must be checked before the output can advance.

## A failure to inject, not ignore

Consider this case in a test fixture: **A write call times out and has no idempotency key**. The expected outcome is **Escalate or reconcile instead of replaying**. For agent failure handling, the fixture should fail if an implementation returns a default success, hides the exception, or carries on
with an unrelated record. For this agent failure handling case, capture the minimum metadata needed to reproduce it, but not the private payload.
The exact agent failure handling test value `3` belongs in the
fixture or policy configuration, so a changed threshold is reviewed instead of being rediscovered in prose.

In agent failure handling, trajectory evidence preserves action order, tool permissions, stop state and any evidence that was not retrieved. For agent failure handling, a correct final paragraph reached through the wrong route is not a pass. In agent failure handling, a safe abstention can be better evidence than a polished unsupported finish because the analyst can see the missing work.

## The Master decision in this lesson

The price service failed and the old agent retried 300 times. Implement
`analyze_e4_6_master(operations)` for a list of operation records. Each has `id`, `outcome` (`success`, `timeout`,
`invalid`, `denied`, `not_found`), `idempotent`, `attempts_used`, `max_attempts` and optional `result`. Classify
`timeout` as `retry` only if idempotent and attempts remain; otherwise `escalate`. `invalid`, `denied` and missing
ids never retry. `success` returns its result. Return `accepted`, `retry_ids`, `escalated_ids`, `omitted_ids` and
`incomplete_report`, where `incomplete_report` lists tool ids not accepted or retried. Also return `attempts_added`
for safe retries. A partial report must say what was omitted rather than silently fill it.

In the agent failure handling task, first validate the typed input. Then apply the agent failure handling mechanism, rather than a universal
average or quality score. For agent failure handling, return fields that expose the result, exception, provenance and decision boundary.
The expected agent failure handling success and failure are both useful evidence for the named review.

## Review discipline and limits

The checks for agent failure handling include a normal route, an exact boundary, a denied or conflicting route, a malformed type and
input preservation. For agent failure handling, this combination prevents the central example from concealing caller mutation,
boolean coercion or an altered identifier. In agent failure handling, deterministic ordering lets another engineer compare the
trace or rerun the fixture.

## The professional boundary

The most consequential limit in agent failure handling is that the mechanism sees only the supplied records and policy version.
A firm reviewing agent failure handling must sample real outcomes, review exceptions and convert significant failures into regression
fixtures. A historical agent failure handling pass or successful fixture is research and operating evidence for this workflow, not a forecast,
suitability determination, client recommendation or execution instruction. The correct standard is a service that
exposes uncertainty, limits harm, fails safely and leaves agent failure handling evidence that another engineer or analyst can replay.
