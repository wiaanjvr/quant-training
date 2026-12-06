# Observability and tracing

Vale & Harrow is building **privacy-aware tracing** because a child span names a parent absent from the trace must not disappear behind fluent output. For privacy-aware tracing, the practical question is not whether a model can describe the work. For privacy-aware tracing, the firm must repeat
the tested decision, expose missing evidence and name the human owner of any consequential next step.

## The mechanism in executable form

A useful trace connects retrieval, model and tool spans, but it should not become an accidental copy of every client prompt.

```python
import hashlib

def safe_span(span):
    principal_hash = hashlib.sha256(
        str(span["client_number"]).encode()
    ).hexdigest()[:12]
    return {
        "span_id": span["span_id"],
        "duration_ms": span["duration_ms"],
        "source_id": span["source_id"],
        "principal_hash": principal_hash,
    }
```

Parent ids preserve the causal path. Tokens and cost are aggregated for operations, while duration is the end-to-end span time. The raw prompt and client number are omitted. A hash supports correlation only when the source system controls re-identification; the hash is not proof of anonymity.

The Master trace normaliser also rejects a duplicate span, unknown span type, missing parent and retention above thirty days. It counts privacy events so the team can see how much reduction occurred. This is observability for diagnosis, not a permission to retain detailed client text in an ordinary log.

## How the firm applies this mechanism

Privacy-aware tracing moves a local AI feature into an operating service. For privacy-aware tracing, the service boundary is expressed as an SLO, a policy decision and a replayable record. The privacy-aware tracing run must still be diagnosable when the provider, trace, evaluator or release version changes. For privacy-aware tracing, a useful success path is one branch beside timeout, denial, privacy rejection and rollback. The decisive rule is to retain timings and identities for diagnosis without retaining prompts or client numbers. For privacy-aware tracing, that sentence is deliberately operational: it names the state or value
that must be checked before the output can advance.

## A failure to inject, not ignore

Consider this case in a test fixture: **A child span names a parent absent from the trace**. The expected outcome is **Reject the broken trace graph**. For privacy-aware tracing, the fixture should fail if an implementation returns a default success, hides the exception, or carries on
with an unrelated record. For this privacy-aware tracing case, capture the minimum metadata needed to reproduce it, but not the private payload.
The exact privacy-aware tracing test value `30` belongs in the
fixture or policy configuration, so a changed threshold is reviewed instead of being rediscovered in prose.

The privacy-aware tracing record connects feature and purpose to measured latency, cost, version, policy outcome and privacy-safe identifiers. For privacy-aware tracing, do not log a raw client prompt merely because an incident might one day be easier to debug. The retained evidence for privacy-aware tracing should be sufficient to replay the control without duplicating the sensitive content it guarded.

## The Master decision in this lesson

Implement privacy-aware trace normalisation in `assess_e5_3(request)`. The request has `trace_id`,
`purpose`, `spans` and `retention_days`. Each span has `span_id`, `parent_id`, `kind`, `duration_ms`, `tokens`,
`cost_usd`, `status`, `prompt`, `client_number` and `source_id`. Keep only trace-safe fields: ids, kind, duration,
tokens, cost, status, source id and SHA-256-derived 12-character `principal_hash` from client number. Discard
`prompt`. Reject duplicate span ids, negative metrics, unknown kind (`retrieve`, `model`, `tool`, `verify`) and
retention over 30 days. Return `trace_id`, `purpose`, `spans`, `span_count`, `duration_ms`, `tokens`, `cost_usd` and
`privacy_events`. Parent references must point to a known span or be `None`.

In the privacy-aware tracing task, first validate the typed input. Then apply the privacy-aware tracing mechanism, rather than a universal
average or quality score. For privacy-aware tracing, return fields that expose the result, exception, provenance and decision boundary.
The expected privacy-aware tracing success and failure are both useful evidence for the named review.

## Review discipline and limits

The checks for privacy-aware tracing include a normal route, an exact boundary, a denied or conflicting route, a malformed type and
input preservation. For privacy-aware tracing, this combination prevents the central example from concealing caller mutation,
boolean coercion or an altered identifier. In privacy-aware tracing, deterministic ordering lets another engineer compare the
trace or rerun the fixture.

## The professional boundary

The most consequential limit in privacy-aware tracing is that the mechanism sees only the supplied records and policy version.
A firm reviewing privacy-aware tracing must sample real outcomes, review exceptions and convert significant failures into regression
fixtures. A historical privacy-aware tracing pass or successful fixture is research and operating evidence for this workflow, not a forecast,
suitability determination, client recommendation or execution instruction. The correct standard is a service that
exposes uncertainty, limits harm, fails safely and leaves privacy-aware tracing evidence that another engineer or analyst can replay.
