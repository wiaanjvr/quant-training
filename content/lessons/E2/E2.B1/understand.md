# The fact-sheet extractor

## The service Camille actually needs

The boss combines prompt contract, strict extraction, paired evaluation, measured token cost and model routing into one controlled service. Part 1 defines a fact sheet's typed fields and units. Part 2 compares paired labels and records failures, sample size and illustrative USD cost. Part 3 chooses a route and returns a release decision owned by a human team.

Structured output is valuable only if it has a deterministic trust boundary. Schema and range checks reject blank IDs, an impossible fee basis-point value or an unsupported currency. They do not prove that a correct-looking value came from the right source page. Keep source verification and a review queue outside the shape check. Bounded retries may correct formatting, but a repeated validation failure should not become an expensive or silent loop.

The evaluation must remain paired and held out. Exact fields are graded exactly; slices expose currencies, fees and source layouts that the aggregate could hide. Record candidate and baseline versions, sample size and every changed failure case. Cost uses separate input and output token rates with currency and pricing assumptions. A route is acceptable when it meets the quality threshold within the budget and latency limit, not because it is the largest or newest model.

The three parts are independent functions so each can be tested, yet their contracts form one service. The third part consumes a strict record and returns model route, workload cost, approval state and an authorised human owner. A failed schema, absent source, denied tool or no eligible route is not a prompt to guess. It is a review or abstention state.

Camille's team retains authority. The service prepares structured research data for people and downstream systems, does not advise clients and does not execute. A held-out pass is evidence for the declared task and versions only; it is not a guarantee of future accuracy, cost or client outcome.

## Running the service safely

The extractor is a chain of explicit contracts. A fact-sheet payload enters with field names, values and units. Validation checks exact keys, the fee range in basis points and the permitted currency. The next stage compares candidate values with independently held expected values. A wrong result is retained as a failure index rather than hidden in a rounded average. Finally, the service joins the validated record to a measured route, cost and authorised owner.

The prompt and provider adapter are intentionally outside the pure functions. This separation lets the test suite prove extraction contracts without pretending that a sandbox ran a network model. In production, the adapter records model, prompt and schema versions, the raw response, validation attempts and tool observations. A validation retry has a finite attempt and cost budget. A denied action, malformed field or missing source moves to review; it does not become a fabricated value.

Cost has units. Input and output tokens use separate rates and a USD per million assumption in this miniature. Real bills must be measured under the selected provider and date. Add tool time, retries, cache misses and concurrency when timing the complete workflow. A cheaper route is eligible only if exact fields, critical safety slices and latency meet the same declared requirements.

## Release evidence and failure handling

A useful release record includes sample size, accuracy, paired regressions, cost, route, schema state and human owner. It should also record why an ineligible route failed. If the compact model does not meet the quality threshold, the fallback is the next measured candidate, not an unobserved provider default. If no model qualifies, the service stops. If a source page is ambiguous, the extraction is sent for human review even when the JSON is valid.

The three parts make a coherent handover: exact record, evidence report, then release decision. Re-run them with a blank fee, unknown currency, negative fee, tie between models and a cost above the budget. Each case must expose a deterministic failure. The final score is evidence about this task, prompt, source layouts and sample only. It is not an accuracy guarantee for every fact sheet and not permission to contact or advise a client.

The release checklist includes source verification, bounded repair attempts, p95 latency, retry cost, cache scope, provider fallback and a named human approver. This closes the loop between a structured response and a service the firm can monitor, stop and reproduce.
