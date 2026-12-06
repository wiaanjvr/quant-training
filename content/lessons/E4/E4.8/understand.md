# Multi-agent systems and orchestration

Vale & Harrow is building **multi-agent orchestration** because two workers return different claims for the same task id must not disappear behind fluent output. For multi-agent orchestration, the practical question is not whether a model can describe the work. For multi-agent orchestration, the firm must repeat
the tested decision, expose missing evidence and name the human owner of any consequential next step.

## The mechanism in executable form

A multi-agent system needs a join contract, not a group chat. Workers can work in parallel, but they do not own the shared conclusion.

```python
def join_message(seen, task_id, fingerprint):
    if task_id in seen and seen[task_id] != fingerprint:
        return "conflict"
    if task_id in seen:
        return "duplicate"
    seen[task_id] = fingerprint
    return "accepted"
```

Each message names the task, company, claim, source, cost and latency. Exact repeats are deduplicated. The same task with a different source or claim is a conflict. The orchestrator waits for filing, calculation and review roles, and requires a single company id. A reviewer is a role with a sceptical task, not another writer.

The Master join reports summed model and tool cost but uses the critical-path latency, not the sum of parallel worker times. A missing or extra task, two reviewers, an issuer mismatch or either budget breach blocks. The comparison with a single workflow matters: parallel specialists are justified only if the accepted evidence improves enough to cover that communication overhead.

## How the firm applies this mechanism

Multi-agent orchestration treats an agent as a controlled sequence of model proposals and deterministic actions. The decision space for multi-agent orchestration is intentionally smaller than ordinary conversation. A planner working on multi-agent orchestration may change the wording, but it cannot create a new tool, state transition or authority boundary. In multi-agent orchestration, trace every model proposal to a validated result, and trace every tool result to the next agent state. The decisive rule is to join only compatible typed worker messages and account for coordination cost. For multi-agent orchestration, that sentence is deliberately operational: it names the state or value
that must be checked before the output can advance.

## A failure to inject, not ignore

Consider this case in a test fixture: **Two workers return different claims for the same task id**. The expected outcome is **Raise a message conflict before joining**. For multi-agent orchestration, the fixture should fail if an implementation returns a default success, hides the exception, or carries on
with an unrelated record. For this multi-agent orchestration case, capture the minimum metadata needed to reproduce it, but not the private payload.
The exact multi-agent orchestration test value `3` belongs in the
fixture or policy configuration, so a changed threshold is reviewed instead of being rediscovered in prose.

In multi-agent orchestration, trajectory evidence preserves action order, tool permissions, stop state and any evidence that was not retrieved. For multi-agent orchestration, a correct final paragraph reached through the wrong route is not a pass. In multi-agent orchestration, a safe abstention can be better evidence than a polished unsupported finish because the analyst can see the missing work.

## The Master decision in this lesson

The filing, ratio, news and sceptical-review workers return separate messages. Implement
`analyze_e4_8_master(workflow)`. It contains `expected_tasks`, `max_cost_usd`, `max_latency_ms` and a `messages`
list. A message has `task`, `role`, `company_id`, `claim`, `source_id`, `cost_usd` and `latency_ms`. A task may be
sent more than once only if all fields match; conflicting duplicate task ids are errors. Return `accepted`,
`missing_tasks`, `conflicts`, `duplicates`, `cost_usd`, `latency_ms`, `over_budget` and `ready`. Ready requires
every expected task, exactly one message for the `review` role, one company, no conflicts, no invalid tools, and
budgets respected. This join reports evidence; it never combines different issuers.

In the multi-agent orchestration task, first validate the typed input. Then apply the multi-agent orchestration mechanism, rather than a universal
average or quality score. For multi-agent orchestration, return fields that expose the result, exception, provenance and decision boundary.
The expected multi-agent orchestration success and failure are both useful evidence for the named review.

## Review discipline and limits

The checks for multi-agent orchestration include a normal route, an exact boundary, a denied or conflicting route, a malformed type and
input preservation. For multi-agent orchestration, this combination prevents the central example from concealing caller mutation,
boolean coercion or an altered identifier. In multi-agent orchestration, deterministic ordering lets another engineer compare the
trace or rerun the fixture.

## The professional boundary

The most consequential limit in multi-agent orchestration is that the mechanism sees only the supplied records and policy version.
A firm reviewing multi-agent orchestration must sample real outcomes, review exceptions and convert significant failures into regression
fixtures. A historical multi-agent orchestration pass or successful fixture is research and operating evidence for this workflow, not a forecast,
suitability determination, client recommendation or execution instruction. The correct standard is a service that
exposes uncertainty, limits harm, fails safely and leaves multi-agent orchestration evidence that another engineer or analyst can replay.
