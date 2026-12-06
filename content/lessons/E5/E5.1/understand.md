# AI system architecture

Vale & Harrow is building **AI system routing** because an interactive query would finish only after its user deadline must not disappear behind fluent output. For AI system routing, the practical question is not whether a model can describe the work. For AI system routing, the firm must repeat
the tested decision, expose missing evidence and name the human owner of any consequential next step.

## The mechanism in executable form

Production architecture begins by routing a workload, because an interactive deadline and an overnight report are different operating products.

```python
def route(deadline_ms, estimate_ms, interactive):
    policy_ms = 250
    if interactive and estimate_ms + policy_ms <= deadline_ms:
        return "sync"
    if not interactive and estimate_ms <= 3_600_000:
        return "async"
    return "blocked"
```

The synchronous route reserves the policy, verification and delivery overhead inside the user deadline. The asynchronous route needs a durable id, queue age and checkpoint. A blocked interactive request does not fall through to an unchecked long-running model call; it exposes a research-only notice.

The Master task assigns ownership to either the request handler or batch worker. It tests the exact deadline boundary, a short-lived queue and an excessive batch. The result is architecture evidence about a tested workload. It does not imply that either route has authority to send a client message or execute a transaction.

## How the firm applies this mechanism

Ai system routing moves a local AI feature into an operating service. For AI system routing, the service boundary is expressed as an SLO, a policy decision and a replayable record. The AI system routing run must still be diagnosable when the provider, trace, evaluator or release version changes. For AI system routing, a useful success path is one branch beside timeout, denial, privacy rejection and rollback. The decisive rule is to route synchronous and asynchronous work inside distinct SLO and durability envelopes. For AI system routing, that sentence is deliberately operational: it names the state or value
that must be checked before the output can advance.

## A failure to inject, not ignore

Consider this case in a test fixture: **An interactive query would finish only after its user deadline**. The expected outcome is **Show the degraded research notice**. For AI system routing, the fixture should fail if an implementation returns a default success, hides the exception, or carries on
with an unrelated record. For this AI system routing case, capture the minimum metadata needed to reproduce it, but not the private payload.
The exact AI system routing test value `2000` belongs in the
fixture or policy configuration, so a changed threshold is reviewed instead of being rediscovered in prose.

The AI system routing record connects feature and purpose to measured latency, cost, version, policy outcome and privacy-safe identifiers. For AI system routing, do not log a raw client prompt merely because an incident might one day be easier to debug. The retained evidence for AI system routing should be sufficient to replay the control without duplicating the sensitive content it guarded.

## The Master decision in this lesson

Build the workload router for Vale & Harrow's AI service. Implement `assess_e5_1(request)`.
The request has `request_id`, `interactive`, `estimated_ms`, `deadline_ms`, `requires_revision` and
`max_queue_age_s`. Interactive work uses `sync` when estimated time plus 250 ms policy overhead fits the deadline;
otherwise it is `blocked` with a useful refusal. A non-interactive job uses `async` only when `max_queue_age_s` is at
least 30 and estimated work is no longer than 3,600,000 ms. Async jobs return a durable `job_id` equal to
`job:` plus the request id. Return `path`, `job_id`, `timeout_ms`, `estimated_slo_met`, `degraded_mode` and
`owner`. A blocked interactive request degrades to `research_only_notice`; an async job is owned by `batch_worker`.
Do not infer an execution or advice authority from the route.

In the AI system routing task, first validate the typed input. Then apply the AI system routing mechanism, rather than a universal
average or quality score. For AI system routing, return fields that expose the result, exception, provenance and decision boundary.
The expected AI system routing success and failure are both useful evidence for the named review.

## Review discipline and limits

The checks for AI system routing include a normal route, an exact boundary, a denied or conflicting route, a malformed type and
input preservation. For AI system routing, this combination prevents the central example from concealing caller mutation,
boolean coercion or an altered identifier. In AI system routing, deterministic ordering lets another engineer compare the
trace or rerun the fixture.

## The professional boundary

The most consequential limit in AI system routing is that the mechanism sees only the supplied records and policy version.
A firm reviewing AI system routing must sample real outcomes, review exceptions and convert significant failures into regression
fixtures. A historical AI system routing pass or successful fixture is research and operating evidence for this workflow, not a forecast,
suitability determination, client recommendation or execution instruction. The correct standard is a service that
exposes uncertainty, limits harm, fails safely and leaves AI system routing evidence that another engineer or analyst can replay.
