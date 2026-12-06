# Model gateways

Vale & Harrow is building **model gateway routing** because the cheapest provider lacks structured-output support must not disappear behind fluent output. For model gateway routing, the practical question is not whether a model can describe the work. For model gateway routing, the firm must repeat
the tested decision, expose missing evidence and name the human owner of any consequential next step.

## The mechanism in executable form

The model gateway is a control point for provider traffic, not a thin vendor rename. It owns team attribution, quota reservation, residency and capability filtering.

```python
def eligible(provider, region, required, latency_limit):
    return (
        provider["region"] == region
        and set(required) <= set(provider["capabilities"])
        and provider["healthy"]
        and provider["supports_schema"]
        and provider["max_latency_ms"] <= latency_limit
    )
```

The least-cost eligible provider can be selected only after these gates. A cheaper provider without structured-output support is not a fallback for a typed task. A provider in another region is not an emergency route. Quota is attributable to the requesting team and reserved before the call.

The Master router compares provider records on the same schema, fails when every candidate crosses a hard boundary and records the remaining quota. A tie is deterministic by provider id. The gateway controls model use; it still delegates research authority and client decisions to the firm.

## How the firm applies this mechanism

Model gateway routing moves a local AI feature into an operating service. For model gateway routing, the service boundary is expressed as an SLO, a policy decision and a replayable record. The model gateway routing run must still be diagnosable when the provider, trace, evaluator or release version changes. For model gateway routing, a useful success path is one branch beside timeout, denial, privacy rejection and rollback. The decisive rule is to reserve quota and require residency, capability, schema and provider health. For model gateway routing, that sentence is deliberately operational: it names the state or value
that must be checked before the output can advance.

## A failure to inject, not ignore

Consider this case in a test fixture: **The cheapest provider lacks structured-output support**. The expected outcome is **Exclude it rather than call it a fallback**. For model gateway routing, the fixture should fail if an implementation returns a default success, hides the exception, or carries on
with an unrelated record. For this model gateway routing case, capture the minimum metadata needed to reproduce it, but not the private payload.
The exact model gateway routing test value `2` belongs in the
fixture or policy configuration, so a changed threshold is reviewed instead of being rediscovered in prose.

The model gateway routing record connects feature and purpose to measured latency, cost, version, policy outcome and privacy-safe identifiers. For model gateway routing, do not log a raw client prompt merely because an incident might one day be easier to debug. The retained evidence for model gateway routing should be sufficient to replay the control without duplicating the sensitive content it guarded.

## The Master decision in this lesson

Implement the firm's model-gateway router in `assess_e5_2(request)`. The request contains `team`,
`purpose`, `region`, `required_capabilities`, `max_usd`, `quota_remaining_usd` and `providers`. Each provider has
`id`, `region`, `capabilities`, `unit_cost_usd`, `healthy`, `supports_schema` and `max_latency_ms`. Reject providers
outside the region, without every capability, unhealthy, schema-incompatible or over the gateway latency limit passed
in `latency_limit_ms`. Sort eligible providers by unit cost then id. Return `provider`, `route`, `reserved_usd`,
`quota_remaining_usd`, `reason` and `audit`, or route `blocked` when quota or candidates fail. Never let a fallback
quietly lose a required capability.

In the model gateway routing task, first validate the typed input. Then apply the model gateway routing mechanism, rather than a universal
average or quality score. For model gateway routing, return fields that expose the result, exception, provenance and decision boundary.
The expected model gateway routing success and failure are both useful evidence for the named review.

## Review discipline and limits

The checks for model gateway routing include a normal route, an exact boundary, a denied or conflicting route, a malformed type and
input preservation. For model gateway routing, this combination prevents the central example from concealing caller mutation,
boolean coercion or an altered identifier. In model gateway routing, deterministic ordering lets another engineer compare the
trace or rerun the fixture.

## The professional boundary

The most consequential limit in model gateway routing is that the mechanism sees only the supplied records and policy version.
A firm reviewing model gateway routing must sample real outcomes, review exceptions and convert significant failures into regression
fixtures. A historical model gateway routing pass or successful fixture is research and operating evidence for this workflow, not a forecast,
suitability determination, client recommendation or execution instruction. The correct standard is a service that
exposes uncertainty, limits harm, fails safely and leaves model gateway routing evidence that another engineer or analyst can replay.
