# Token economics and latency

## The firm problem

Summarising the universe overnight costs too much and finishes after the morning meeting. Eleanor needs input and output units, a time-to-first-token distinction, throughput and a workload estimate that exposes trade-offs.

The deliverable is a bounded engineering function, not a chat trick. The token-economics and capacity plan turns request count, input/output tokens, separate rates, request time, deadline and concurrency into USD cost, elapsed minutes, deadline state and concurrency only after the application has identified the task, configuration and authorised consumer. This lesson makes that contract concrete.

## The mechanism

Token cost is a billed input quantity times input price per token plus billed output quantity times output price per token, with separate rates for cache hits when applicable. Latency is more than a single mean: time to first token measures interactive delay, output throughput measures generation speed, and end-to-end time includes queueing, tools and retries. Batching or concurrency can raise throughput while also causing queueing or rate-limit failures.

The sandbox isolates the token-economics and capacity plan in ordinary Python so the player can test a USD 13.20 batch that misses the morning meeting because queue time was omitted without a remote provider deciding the result. The local boundary must remain correct when zero requests, unequal token rates, negative timing and unrealistically high concurrency; a future API adapter may add variability but cannot repair the contract. A provider adapter may later fill the model call, yet the application should still receive the same USD cost, elapsed minutes, deadline state and concurrency.

```python
def estimate(tokens_in, tokens_out, input_per_1m, output_per_1m):
    return tokens_in * input_per_1m / 1_000_000 + tokens_out * output_per_1m / 1_000_000

cost_each = estimate(2_400, 300, 2.0, 6.0)
print(round(cost_each, 5), round(cost_each * 2_000, 2))
```

Run the token-economics and capacity plan and then change one input at a time. Reconstruct the exact USD cost, elapsed minutes, deadline state and concurrency from request count, input/output tokens, separate rates, request time, deadline and concurrency, provider/model tariff date and measured workload version and the documented rates or rules. If another analyst cannot replay token-economics and capacity plan from provider/model tariff date and measured workload version, its USD cost, elapsed minutes, deadline state and concurrency remains a demo rather than service evidence.

## Implement the production boundary

The pure function should turn validated request count, input/output tokens, separate rates, request time, deadline and concurrency into USD cost, elapsed minutes, deadline state and concurrency. Keep provider, clock, cache or tool dependencies around the pure token-economics and capacity plan rather than hidden inside its validated transformation. Its audit row needs the task identifier, provider/model tariff date and measured workload version, validation state and a safe failure reason. An adapter may add a model response or timing value, but it must not change the downstream shape of the token-economics and capacity plan.

For the private-wealth token-economics and capacity plan, absent evidence, prohibited intent and malformed USD cost, elapsed minutes, deadline state and concurrency require different response paths. An absent source can produce abstention. A recommendation or execution request can produce a policy refusal. Malformed data enters the bounded repair or review route. Never coerce one of these states into a normal USD cost, elapsed minutes, deadline state and concurrency merely to satisfy a JSON shape.

## Test the failure that matters

Use zero requests, unequal token rates, negative timing and unrealistically high concurrency as the main edge set. Include a USD 13.20 batch that misses the morning meeting because queue time was omitted as a regression with an expected safe state, not as a screenshot. The token-economics and capacity plan test must state which of its refusal, repair, route or review states occurred and preserve the record ID that produced it. A contract that passes only one attractive response is a prototype.

Evaluate token-economics and capacity plan against the prior process on comparable cases, especially where a USD 13.20 batch that misses the morning meeting because queue time was omitted appears. For this lesson, measure per-request USD, end-to-end p95, throughput and deadline pass rate and inspect its task slices; do not replace a dangerous failure with a higher average. Version provider/model tariff date and measured workload version whenever an input, model, schema, tool or source dependency changes.

## Cost, latency and release

Keep the actual billed input, output, cached and retry token categories visible with the relevant token, request, USD, second or cache unit. Include the retries, tool calls, cache behaviour, queueing or concurrency that materially affect the token-economics and capacity plan workload. A cheaper token-economics and capacity plan is ineligible after a failed boundary, and a faster one is useless if the reviewer must reconstruct request count, input/output tokens, separate rates, request time, deadline and concurrency.

A release record should contain the measured per-request USD, end-to-end p95, throughput and deadline pass rate, sample, configuration, operating budget and named human owner. a measured miniature is a workload estimate, not a guaranteed provider bill or completion time. The returned USD cost, elapsed minutes, deadline state and concurrency from token-economics and capacity plan may support research, but it cannot determine suitability or act autonomously.

Implement establishes the smallest contract. Apply uses it over realistic firm records and exposes the task's failure state. Master asks for a defensible release or refusal using per-request USD, end-to-end p95, throughput and deadline pass rate, the actual billed input, output, cached and retry token categories and the stated boundary. The release question for token-economics and capacity plan is whether per-request USD, end-to-end p95, throughput and deadline pass rate survives the named edge and cost tests, not whether generated wording sounds confident.
