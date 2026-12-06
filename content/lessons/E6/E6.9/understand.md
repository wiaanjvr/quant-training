# Automated research workflows and multi-agent research teams

Vale & Harrow is building **multi-agent research workflow** because retrieval and drafting complete but the challenge role is absent must not disappear behind fluent output. For multi-agent research workflow, the practical question is not whether a model can describe the work. For multi-agent research workflow, the firm must repeat
the tested decision, expose missing evidence and name the human owner of any consequential next step.

## The mechanism in executable form

An end-to-end research workflow is a join over typed specialist outputs, with a sceptical role at the checkpoint.

```python
def complete_roles(tasks):
    accepted = [task for task in tasks if task["status"] == "accepted"]
    roles = {task["role"] for task in accepted}
    required = {"retrieval", "calculation", "challenge", "draft"}
    return roles == required, sorted(roles)
```

The task must stay on the same company and as-of date, and every accepted specialist output needs sources. Exact operation replays are deduplicated. The same key with changed evidence is a conflict, while timeouts remain visible retries. The critic is required even when retrieval and drafting are complete.

The Master workflow measures total team cost and critical-path latency, then requires a named human reviewer. Cost and coordination can make a multi-agent system worse than a deterministic workflow even when all agents are fluent. `authority` remains research support, and the analyst decides how or whether the sourced research changes an investment argument.

## How the firm applies this mechanism

Multi-agent research workflow applies AI to a concrete private-wealth research artefact. For multi-agent research workflow, the input remains tied to a company, client, source, period, unit and permission context. In multi-agent research workflow, generated language may propose structure or prose, but deterministic values and verified records define the result. A polished multi-agent research workflow note is never allowed to replace the data that a reviewer can inspect. The decisive rule is to join sourced specialist results at compatible checkpoints with a sceptical reviewer. For multi-agent research workflow, that sentence is deliberately operational: it names the state or value
that must be checked before the output can advance.

## A failure to inject, not ignore

Consider this case in a test fixture: **Retrieval and drafting complete but the challenge role is absent**. The expected outcome is **Block the team before analyst hand-off**. For multi-agent research workflow, the fixture should fail if an implementation returns a default success, hides the exception, or carries on
with an unrelated record. For this multi-agent research workflow case, capture the minimum metadata needed to reproduce it, but not the private payload.
The exact multi-agent research workflow test value `4` belongs in the
fixture or policy configuration, so a changed threshold is reviewed instead of being rediscovered in prose.

The analyst-facing evidence for multi-agent research workflow keeps source dates and units beside material claims. It distinguishes a computed multi-agent research workflow historical value from a scenario or an interpretation, and it records what could not be verified. For multi-agent research workflow, client scope is a hard partition. A useful multi-agent research workflow finding for one family must not be reused in another family's report simply because the investment topic is similar.

## The Master decision in this lesson

Orchestrate the end-to-end research team in `assess_e6_9(workflow)`. It contains `company_id`,
`as_of`, `tasks`, `cost_budget_usd`, `latency_budget_ms`, and `human_reviewer`. Each task has `id`, `role`
(`retrieval`, `calculation`, `challenge`, `draft`), `company_id`, `as_of`, `status` (`accepted`, `timeout`,
`conflict`, `blocked`), `source_ids`, `cost_usd`, `latency_ms`, `idempotency_key` and `revision`. Duplicate
idempotency keys deduplicate only exact records; changed records conflict. Require one challenge task, no non-accepted
states, at least one source for every role, matching company and as-of, and named human review. Return `ready`,
`completed_roles`, `retry_ids`, `blocked_ids`, `conflict_ids`, `duplicate_count`, `cost_usd`, `critical_latency_ms`,
`next_action` and `authority`. Authority is always `research_support`.

In the multi-agent research workflow task, first validate the typed input. Then apply the multi-agent research workflow mechanism, rather than a universal
average or quality score. For multi-agent research workflow, return fields that expose the result, exception, provenance and decision boundary.
The expected multi-agent research workflow success and failure are both useful evidence for the named review.

## Review discipline and limits

The checks for multi-agent research workflow include a normal route, an exact boundary, a denied or conflicting route, a malformed type and
input preservation. For multi-agent research workflow, this combination prevents the central example from concealing caller mutation,
boolean coercion or an altered identifier. In multi-agent research workflow, deterministic ordering lets another engineer compare the
trace or rerun the fixture.

## The professional boundary

The most consequential limit in multi-agent research workflow is that the mechanism sees only the supplied records and policy version.
A firm reviewing multi-agent research workflow must sample real outcomes, review exceptions and convert significant failures into regression
fixtures. A historical multi-agent research workflow pass or successful fixture is research and operating evidence for this workflow, not a forecast,
suitability determination, client recommendation or execution instruction. The correct standard is a service that
exposes uncertainty, limits harm, fails safely and leaves multi-agent research workflow evidence that another engineer or analyst can replay.
