# Prompt engineering

## The firm problem

Tobias receives a different emphasis from the same earnings release on each run. The issue is not a missing adjective: the prompt does not define the role, evidence, task and output boundary tightly enough to test.

The deliverable is a bounded engineering function, not a chat trick. The prompt contract turns release ID, prompt version, source passage and audience into a role-context-task-constraints-format prompt only after the application has identified the task, configuration and authorised consumer. This lesson makes that contract concrete.

## The mechanism

A prompt is a versioned program written partly in natural language. A useful structure separates role, context, task, constraints and output format. Few-shot examples demonstrate boundary cases, but they consume context and can encode accidental patterns. Prompt iteration compares versions on a fixed evaluation set. It is an experiment with a baseline, not a subjective polish cycle.

The sandbox isolates the prompt contract in ordinary Python so the player can test a summary that changes emphasis because the house format was implicit without a remote provider deciding the result. The local boundary must remain correct when an omitted source, a blank audience and two examples that accidentally teach the wrong structure; a future API adapter may add variability but cannot repair the contract. A provider adapter may later fill the model call, yet the application should still receive the same a role-context-task-constraints-format prompt.

```python
def render_prompt(version, source, audience):
    return f"""ROLE: research drafter
AUDIENCE: {audience}
TASK: Extract material changes only.
EVIDENCE: {source}
FORMAT: bullet; figure; source clause
VERSION: {version}"""

print(render_prompt("p3", "Revenue rose 4%; margin fell 2 points.", "Tobias"))
```

Run the prompt contract and then change one input at a time. Reconstruct the exact a role-context-task-constraints-format prompt from release ID, prompt version, source passage and audience, prompt version plus fixed source text and audience and the documented rates or rules. If another analyst cannot replay prompt contract from prompt version plus fixed source text and audience, its a role-context-task-constraints-format prompt remains a demo rather than service evidence.

## Implement the production boundary

The pure function should turn validated release ID, prompt version, source passage and audience into a role-context-task-constraints-format prompt. Keep provider, clock, cache or tool dependencies around the pure prompt contract rather than hidden inside its validated transformation. Its audit row needs the task identifier, prompt version plus fixed source text and audience, validation state and a safe failure reason. An adapter may add a model response or timing value, but it must not change the downstream shape of the prompt contract.

For the private-wealth prompt contract, absent evidence, prohibited intent and malformed a role-context-task-constraints-format prompt require different response paths. An absent source can produce abstention. A recommendation or execution request can produce a policy refusal. Malformed data enters the bounded repair or review route. Never coerce one of these states into a normal a role-context-task-constraints-format prompt merely to satisfy a JSON shape.

## Test the failure that matters

Use an omitted source, a blank audience and two examples that accidentally teach the wrong structure as the main edge set. Include a summary that changes emphasis because the house format was implicit as a regression with an expected safe state, not as a screenshot. The prompt contract test must state which of its refusal, repair, route or review states occurred and preserve the record ID that produced it. A contract that passes only one attractive response is a prototype.

Evaluate prompt contract against the prior process on comparable cases, especially where a summary that changes emphasis because the house format was implicit appears. For this lesson, measure paired field completeness and held-out release-set score and inspect its task slices; do not replace a dangerous failure with a higher average. Version prompt version plus fixed source text and audience whenever an input, model, schema, tool or source dependency changes.

## Cost, latency and release

Keep input and output tokens used by the fixed prompt template visible with the relevant token, request, USD, second or cache unit. Include the retries, tool calls, cache behaviour, queueing or concurrency that materially affect the prompt contract workload. A cheaper prompt contract is ineligible after a failed boundary, and a faster one is useless if the reviewer must reconstruct release ID, prompt version, source passage and audience.

A release record should contain the measured paired field completeness and held-out release-set score, sample, configuration, operating budget and named human owner. a polished summary can still omit a material source fact or exceed its authority. The returned a role-context-task-constraints-format prompt from prompt contract may support research, but it cannot determine suitability or act autonomously.

Implement establishes the smallest contract. Apply uses it over realistic firm records and exposes the task's failure state. Master asks for a defensible release or refusal using paired field completeness and held-out release-set score, input and output tokens used by the fixed prompt template and the stated boundary. The release question for prompt contract is whether paired field completeness and held-out release-set score survives the named edge and cost tests, not whether generated wording sounds confident.
