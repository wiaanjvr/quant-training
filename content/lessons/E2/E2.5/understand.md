# Model evaluation

## The firm problem

Mira changed one sentence and the output 'feels better'. Tobias asks for a held-out test, an uncertainty estimate and a regression view rather than an adjective.

The deliverable is a bounded engineering function, not a chat trick. The paired evaluation turns candidate, baseline and slice labels for the same case set into paired rates, lift, regression indices and per-slice scores only after the application has identified the task, configuration and authorised consumer. This lesson makes that contract concrete.

## The mechanism

An evaluation set represents real task classes with inputs, expected evidence or labels, ownership and refresh rules. Exact graders test deterministic fields, rubric graders score defined behaviours, and model graders are themselves noisy and require calibration. Compare a candidate and baseline on the same cases. Bootstrap resampling estimates sampling uncertainty, while repeated model runs expose generation variance.

The sandbox isolates the paired evaluation in ordinary Python so the player can test a higher overall score hiding one fee-extraction regression without a remote provider deciding the result. The local boundary must remain correct when an unpaired list, an unseen slice with no cases and a tied binary outcome; a future API adapter may add variability but cannot repair the contract. A provider adapter may later fill the model call, yet the application should still receive the same paired rates, lift, regression indices and per-slice scores.

```python
candidate = [1, 1, 0, 1, 1]
baseline = [1, 0, 0, 1, 0]
score = lambda rows: sum(rows) / len(rows)
print(score(candidate), score(baseline), score(candidate) - score(baseline))
```

Run the paired evaluation and then change one input at a time. Reconstruct the exact paired rates, lift, regression indices and per-slice scores from candidate, baseline and slice labels for the same case set, frozen case set, prompt/model versions and grader definition and the documented rates or rules. If another analyst cannot replay paired evaluation from frozen case set, prompt/model versions and grader definition, its paired rates, lift, regression indices and per-slice scores remains a demo rather than service evidence.

## Implement the production boundary

The pure function should turn validated candidate, baseline and slice labels for the same case set into paired rates, lift, regression indices and per-slice scores. Keep provider, clock, cache or tool dependencies around the pure paired evaluation rather than hidden inside its validated transformation. Its audit row needs the task identifier, frozen case set, prompt/model versions and grader definition, validation state and a safe failure reason. An adapter may add a model response or timing value, but it must not change the downstream shape of the paired evaluation.

For the private-wealth paired evaluation, absent evidence, prohibited intent and malformed paired rates, lift, regression indices and per-slice scores require different response paths. An absent source can produce abstention. A recommendation or execution request can produce a policy refusal. Malformed data enters the bounded repair or review route. Never coerce one of these states into a normal paired rates, lift, regression indices and per-slice scores merely to satisfy a JSON shape.

## Test the failure that matters

Use an unpaired list, an unseen slice with no cases and a tied binary outcome as the main edge set. Include a higher overall score hiding one fee-extraction regression as a regression with an expected safe state, not as a screenshot. The paired evaluation test must state which of its refusal, repair, route or review states occurred and preserve the record ID that produced it. A contract that passes only one attractive response is a prototype.

Evaluate paired evaluation against the prior process on comparable cases, especially where a higher overall score hiding one fee-extraction regression appears. For this lesson, measure paired success difference, sample size and dangerous-slice regression count and inspect its task slices; do not replace a dangerous failure with a higher average. Version frozen case set, prompt/model versions and grader definition whenever an input, model, schema, tool or source dependency changes.

## Cost, latency and release

Keep repeated candidate and baseline runs needed to expose variance visible with the relevant token, request, USD, second or cache unit. Include the retries, tool calls, cache behaviour, queueing or concurrency that materially affect the paired evaluation workload. A cheaper paired evaluation is ineligible after a failed boundary, and a faster one is useless if the reviewer must reconstruct candidate, baseline and slice labels for the same case set.

A release record should contain the measured paired success difference, sample size and dangerous-slice regression count, sample, configuration, operating budget and named human owner. the sampled confidence interval cannot certify future production cases. The returned paired rates, lift, regression indices and per-slice scores from paired evaluation may support research, but it cannot determine suitability or act autonomously.

Implement establishes the smallest contract. Apply uses it over realistic firm records and exposes the task's failure state. Master asks for a defensible release or refusal using paired success difference, sample size and dangerous-slice regression count, repeated candidate and baseline runs needed to expose variance and the stated boundary. The release question for paired evaluation is whether paired success difference, sample size and dangerous-slice regression count survives the named edge and cost tests, not whether generated wording sounds confident.
