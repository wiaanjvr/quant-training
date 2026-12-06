# Model selection and routing

## The firm problem

The largest model checks whether a filing is in English and writes a complex comparison. Mira wants the cheapest model that passes each task's evidence and quality threshold, with escalation and fallback when uncertainty rises.

The deliverable is a bounded engineering function, not a chat trick. The model route turns measured quality, cost and latency for each model, plus confidence and schema state into cheapest eligible draft route or a quality-first fallback only after the application has identified the task, configuration and authorised consumer. This lesson makes that contract concrete.

## The mechanism

Model selection optimises a constrained objective: meet a task-specific quality and safety threshold within cost and latency budgets. Routing classifies difficulty or risk before selecting a candidate. Cheap-first routing can escalate on low confidence, missing schema, low retrieval evidence or deterministic policy checks. A fallback switches provider or model while preserving the task contract and audit fields.

The sandbox isolates the model route in ordinary Python so the player can test the largest model handling a language check even though a compact model passes without a remote provider deciding the result. The local boundary must remain correct when no eligible model, low confidence, invalid structured output and equal model cost; a future API adapter may add variability but cannot repair the contract. A provider adapter may later fill the model call, yet the application should still receive the same cheapest eligible draft route or a quality-first fallback.

```python
models = {
    "small": {"quality": .88, "cost": .004, "latency_s": .5},
    "large": {"quality": .96, "cost": .030, "latency_s": 2.0},
}
eligible = {name: spec for name, spec in models.items() if spec["quality"] >= .85}
selected = min(eligible, key=lambda name: eligible[name]["cost"])
print(selected)
```

Run the model route and then change one input at a time. Reconstruct the exact cheapest eligible draft route or a quality-first fallback from measured quality, cost and latency for each model, plus confidence and schema state, task, model, evaluation-set and routing-rule versions and the documented rates or rules. If another analyst cannot replay model route from task, model, evaluation-set and routing-rule versions, its cheapest eligible draft route or a quality-first fallback remains a demo rather than service evidence.

## Implement the production boundary

The pure function should turn validated measured quality, cost and latency for each model, plus confidence and schema state into cheapest eligible draft route or a quality-first fallback. Keep provider, clock, cache or tool dependencies around the pure model route rather than hidden inside its validated transformation. Its audit row needs the task identifier, task, model, evaluation-set and routing-rule versions, validation state and a safe failure reason. An adapter may add a model response or timing value, but it must not change the downstream shape of the model route.

For the private-wealth model route, absent evidence, prohibited intent and malformed cheapest eligible draft route or a quality-first fallback require different response paths. An absent source can produce abstention. A recommendation or execution request can produce a policy refusal. Malformed data enters the bounded repair or review route. Never coerce one of these states into a normal cheapest eligible draft route or a quality-first fallback merely to satisfy a JSON shape.

## Test the failure that matters

Use no eligible model, low confidence, invalid structured output and equal model cost as the main edge set. Include the largest model handling a language check even though a compact model passes as a regression with an expected safe state, not as a screenshot. The model route test must state which of its refusal, repair, route or review states occurred and preserve the record ID that produced it. A contract that passes only one attractive response is a prototype.

Evaluate model route against the prior process on comparable cases, especially where the largest model handling a language check even though a compact model passes appears. For this lesson, measure task/safety threshold pass rate, route cost and fallback frequency and inspect its task slices; do not replace a dangerous failure with a higher average. Version task, model, evaluation-set and routing-rule versions whenever an input, model, schema, tool or source dependency changes.

## Cost, latency and release

Keep measured USD and p95 latency for the selected and fallback paths visible with the relevant token, request, USD, second or cache unit. Include the retries, tool calls, cache behaviour, queueing or concurrency that materially affect the model route workload. A cheaper model route is ineligible after a failed boundary, and a faster one is useless if the reviewer must reconstruct measured quality, cost and latency for each model, plus confidence and schema state.

A release record should contain the measured task/safety threshold pass rate, route cost and fallback frequency, sample, configuration, operating budget and named human owner. the router chooses among tested candidates and cannot create client or execution authority. The returned cheapest eligible draft route or a quality-first fallback from model route may support research, but it cannot determine suitability or act autonomously.

Implement establishes the smallest contract. Apply uses it over realistic firm records and exposes the task's failure state. Master asks for a defensible release or refusal using task/safety threshold pass rate, route cost and fallback frequency, measured USD and p95 latency for the selected and fallback paths and the stated boundary. The release question for model route is whether task/safety threshold pass rate, route cost and fallback frequency survives the named edge and cost tests, not whether generated wording sounds confident.
