# Prompt caching

## The firm problem

Two thousand requests resend the same house-style guide. The repeated prefix should be reused, but a document-specific cache must not return one client family's answer to another.

The deliverable is a bounded engineering function, not a chat trick. The cache-scope plan turns stable prefix tokens, request count, rates, model/prompt/source versions, entitlement and TTL into cache savings and an audience-scoped response key only after the application has identified the task, configuration and authorised consumer. This lesson makes that contract concrete.

## The mechanism

A provider prompt cache may reuse previously processed stable token prefixes at a different billed rate. Cache-friendly design puts invariant system and policy text before request-specific evidence. Response caching stores a completed answer for an exact reusable input and configuration. Its key must include model, prompt version, tool state, source version and audience permissions.

The sandbox isolates the cache-scope plan in ordinary Python so the player can test a cached client-family answer reused for a different entitlement without a remote provider deciding the result. The local boundary must remain correct when one request, a changed source during TTL and a personal-advice response; a future API adapter may add variability but cannot repair the contract. A provider adapter may later fill the model call, yet the application should still receive the same cache savings and an audience-scoped response key.

```python
def cache_impact(requests, prefix_tokens, uncached_rate, cached_rate, per_1m=True):
    unit = 1_000_000
    cached = requests - 1
    return prefix_tokens * (uncached_rate + cached * cached_rate) / unit

print(round(cache_impact(2_000, 6_000, 2.0, 0.4), 3))
```

Run the cache-scope plan and then change one input at a time. Reconstruct the exact cache savings and an audience-scoped response key from stable prefix tokens, request count, rates, model/prompt/source versions, entitlement and TTL, complete model-prompt-source-entitlement key and the documented rates or rules. If another analyst cannot replay cache-scope plan from complete model-prompt-source-entitlement key, its cache savings and an audience-scoped response key remains a demo rather than service evidence.

## Implement the production boundary

The pure function should turn validated stable prefix tokens, request count, rates, model/prompt/source versions, entitlement and TTL into cache savings and an audience-scoped response key. Keep provider, clock, cache or tool dependencies around the pure cache-scope plan rather than hidden inside its validated transformation. Its audit row needs the task identifier, complete model-prompt-source-entitlement key, validation state and a safe failure reason. An adapter may add a model response or timing value, but it must not change the downstream shape of the cache-scope plan.

For the private-wealth cache-scope plan, absent evidence, prohibited intent and malformed cache savings and an audience-scoped response key require different response paths. An absent source can produce abstention. A recommendation or execution request can produce a policy refusal. Malformed data enters the bounded repair or review route. Never coerce one of these states into a normal cache savings and an audience-scoped response key merely to satisfy a JSON shape.

## Test the failure that matters

Use one request, a changed source during TTL and a personal-advice response as the main edge set. Include a cached client-family answer reused for a different entitlement as a regression with an expected safe state, not as a screenshot. The cache-scope plan test must state which of its refusal, repair, route or review states occurred and preserve the record ID that produced it. A contract that passes only one attractive response is a prototype.

Evaluate cache-scope plan against the prior process on comparable cases, especially where a cached client-family answer reused for a different entitlement appears. For this lesson, measure hit rate, bill after misses and stale-answer incidents and inspect its task slices; do not replace a dangerous failure with a higher average. Version complete model-prompt-source-entitlement key whenever an input, model, schema, tool or source dependency changes.

## Cost, latency and release

Keep first miss, later cached input, uncached variable input and output tokens visible with the relevant token, request, USD, second or cache unit. Include the retries, tool calls, cache behaviour, queueing or concurrency that materially affect the cache-scope plan workload. A cheaper cache-scope plan is ineligible after a failed boundary, and a faster one is useless if the reviewer must reconstruct stable prefix tokens, request count, rates, model/prompt/source versions, entitlement and TTL.

A release record should contain the measured hit rate, bill after misses and stale-answer incidents, sample, configuration, operating budget and named human owner. a prefix cache saves some repeated processing but does not make every token or response free. The returned cache savings and an audience-scoped response key from cache-scope plan may support research, but it cannot determine suitability or act autonomously.

Implement establishes the smallest contract. Apply uses it over realistic firm records and exposes the task's failure state. Master asks for a defensible release or refusal using hit rate, bill after misses and stale-answer incidents, first miss, later cached input, uncached variable input and output tokens and the stated boundary. The release question for cache-scope plan is whether hit rate, bill after misses and stale-answer incidents survives the named edge and cost tests, not whether generated wording sounds confident.
