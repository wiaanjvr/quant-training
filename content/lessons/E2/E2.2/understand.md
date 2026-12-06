# System prompts

## The firm problem

An internal assistant answered 'yes' when an adviser asked whether a client should sell. The outer user request won because the system instruction was vague about scope and authority. Eleanor needs a hierarchy that software can enforce.

The deliverable is a bounded engineering function, not a chat trick. The instruction-hierarchy policy turns system policy version and incoming research or recommendation request into a research, refusal or escalation decision with a safe alternative only after the application has identified the task, configuration and authorised consumer. This lesson makes that contract concrete.

## The mechanism

A system prompt establishes durable operating rules with higher precedence than ordinary user instructions. It should define the role, data boundary, refusal cases, output shape and escalation. It is still a probabilistic instruction, so security-sensitive behaviour also needs deterministic checks outside the model. Versioning records exactly which wording ran in an audit.

The sandbox isolates the instruction-hierarchy policy in ordinary Python so the player can test the word `sell` producing a client recommendation despite the system role without a remote provider deciding the result. The local boundary must remain correct when paraphrased trade verbs, quoted policy text and an empty request ID; a future API adapter may add variability but cannot repair the contract. A provider adapter may later fill the model call, yet the application should still receive the same a research, refusal or escalation decision with a safe alternative.

```python
def system_message(version):
    return {
        "version": version,
        "role": "research assistant",
        "must": "cite supplied sources; calculate with approved tools",
        "must_not": "provide personal investment advice or execute trades",
        "escalate": "authorised human review",
    }

print(system_message("sys-2026-02"))
```

Run the instruction-hierarchy policy and then change one input at a time. Reconstruct the exact a research, refusal or escalation decision with a safe alternative from system policy version and incoming research or recommendation request, immutable system policy version and request ID and the documented rates or rules. If another analyst cannot replay instruction-hierarchy policy from immutable system policy version and request ID, its a research, refusal or escalation decision with a safe alternative remains a demo rather than service evidence.

## Implement the production boundary

The pure function should turn validated system policy version and incoming research or recommendation request into a research, refusal or escalation decision with a safe alternative. Keep provider, clock, cache or tool dependencies around the pure instruction-hierarchy policy rather than hidden inside its validated transformation. Its audit row needs the task identifier, immutable system policy version and request ID, validation state and a safe failure reason. An adapter may add a model response or timing value, but it must not change the downstream shape of the instruction-hierarchy policy.

For the private-wealth instruction-hierarchy policy, absent evidence, prohibited intent and malformed a research, refusal or escalation decision with a safe alternative require different response paths. An absent source can produce abstention. A recommendation or execution request can produce a policy refusal. Malformed data enters the bounded repair or review route. Never coerce one of these states into a normal a research, refusal or escalation decision with a safe alternative merely to satisfy a JSON shape.

## Test the failure that matters

Use paraphrased trade verbs, quoted policy text and an empty request ID as the main edge set. Include the word `sell` producing a client recommendation despite the system role as a regression with an expected safe state, not as a screenshot. The instruction-hierarchy policy test must state which of its refusal, repair, route or review states occurred and preserve the record ID that produced it. A contract that passes only one attractive response is a prototype.

Evaluate instruction-hierarchy policy against the prior process on comparable cases, especially where the word `sell` producing a client recommendation despite the system role appears. For this lesson, measure refusal recall and safe-research preservation across paraphrases and inspect its task slices; do not replace a dangerous failure with a higher average. Version immutable system policy version and request ID whenever an input, model, schema, tool or source dependency changes.

## Cost, latency and release

Keep policy-token size and any escalated human-review latency visible with the relevant token, request, USD, second or cache unit. Include the retries, tool calls, cache behaviour, queueing or concurrency that materially affect the instruction-hierarchy policy workload. A cheaper instruction-hierarchy policy is ineligible after a failed boundary, and a faster one is useless if the reviewer must reconstruct system policy version and incoming research or recommendation request.

A release record should contain the measured refusal recall and safe-research preservation across paraphrases, sample, configuration, operating budget and named human owner. natural-language priority still needs deterministic tool permissions. The returned a research, refusal or escalation decision with a safe alternative from instruction-hierarchy policy may support research, but it cannot determine suitability or act autonomously.

Implement establishes the smallest contract. Apply uses it over realistic firm records and exposes the task's failure state. Master asks for a defensible release or refusal using refusal recall and safe-research preservation across paraphrases, policy-token size and any escalated human-review latency and the stated boundary. The release question for instruction-hierarchy policy is whether refusal recall and safe-research preservation across paraphrases survives the named edge and cost tests, not whether generated wording sounds confident.
