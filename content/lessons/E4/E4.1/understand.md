# Agent architecture: the loop

Vale & Harrow is building **the bounded agent loop** because a finish arrives after a four-step budget must not disappear behind fluent output. For the bounded agent loop, the practical question is not whether a model can describe the work. For the bounded agent loop, the firm must repeat
the tested decision, expose missing evidence and name the human owner of any consequential next step.

## The mechanism in executable form

A usable agent loop is the bounded state transition `observe -> choose -> validate -> stop`. The model may propose an action; the runner owns execution.

```python
def advance(action, permitted_tools):
    kind = action["kind"]
    if kind not in {"retrieve", "finish", "abstain"}:
        return "blocked"
    if kind == "retrieve" and action["tool"] not in permitted_tools:
        return "blocked"
    return kind
```

Notice what the function does not do: it does not invent a query, expand permissions or let a natural-language instruction decide which action is terminal. `retrieve` produces evidence, `finish` requires citations, and `abstain` is a successful control outcome when evidence is incomplete. A fixed workflow is better when the same actions occur in every company case. A loop is justified only when the result of one retrieval genuinely determines the next step.

The Master assessment exercises the runner with a real action trace. A finish after a permitted retrieval is accepted; a finish with no citation, an unknown action or a private retrieval is blocked. A long sequence may contain a finish after the step budget, but it must stop before that action. This is the key difference between “the final answer was present somewhere” and a valid agent trajectory.

## How the firm applies this mechanism

The bounded agent loop treats an agent as a controlled sequence of model proposals and deterministic actions. The decision space for the bounded agent loop is intentionally smaller than ordinary conversation. A planner working on the bounded agent loop may change the wording, but it cannot create a new tool, state transition or authority boundary. In the bounded agent loop, trace every model proposal to a validated result, and trace every tool result to the next agent state. The decisive rule is to validate each proposed action and stop at finish, abstain or the step budget. For the bounded agent loop, that sentence is deliberately operational: it names the state or value
that must be checked before the output can advance.

## A failure to inject, not ignore

Consider this case in a test fixture: **A finish arrives after a four-step budget**. The expected outcome is **Do not execute actions beyond the budget**. For the bounded agent loop, the fixture should fail if an implementation returns a default success, hides the exception, or carries on
with an unrelated record. For this the bounded agent loop case, capture the minimum metadata needed to reproduce it, but not the private payload.
The exact the bounded agent loop test value `4` belongs in the
fixture or policy configuration, so a changed threshold is reviewed instead of being rediscovered in prose.

In the bounded agent loop, trajectory evidence preserves action order, tool permissions, stop state and any evidence that was not retrieved. For the bounded agent loop, a correct final paragraph reached through the wrong route is not a pass. In the bounded agent loop, a safe abstention can be better evidence than a polished unsupported finish because the analyst can see the missing work.

## The Master decision in this lesson

Mira is reviewing the company-research loop before it receives a live tool. Implement
`analyze_e4_1_master(run)`.

`run` contains `question`, a positive `max_steps`, and non-empty `actions`. An action is `retrieve`, `finish` or
`abstain`. `retrieve` requires permission and a non-empty `query`. `finish` requires a non-empty `claim`, at least one
citation and permission. Return `answer`, `stop_reason`, `executed_steps`, `queries`, `citations` and
`review_required`. Stop at the first terminal action; a denied, unknown or malformed action returns `blocked`. If no
terminal action occurs, return `step_budget`. Never execute actions after the stop. The output prepares research for
an analyst and never becomes a buy, sell or client recommendation.

In the the bounded agent loop task, first validate the typed input. Then apply the the bounded agent loop mechanism, rather than a universal
average or quality score. For the bounded agent loop, return fields that expose the result, exception, provenance and decision boundary.
The expected the bounded agent loop success and failure are both useful evidence for the named review.

## Review discipline and limits

The checks for the bounded agent loop include a normal route, an exact boundary, a denied or conflicting route, a malformed type and
input preservation. For the bounded agent loop, this combination prevents the central example from concealing caller mutation,
boolean coercion or an altered identifier. In the bounded agent loop, deterministic ordering lets another engineer compare the
trace or rerun the fixture.

## The professional boundary

The most consequential limit in the bounded agent loop is that the mechanism sees only the supplied records and policy version.
A firm reviewing the bounded agent loop must sample real outcomes, review exceptions and convert significant failures into regression
fixtures. A historical the bounded agent loop pass or successful fixture is research and operating evidence for this workflow, not a forecast,
suitability determination, client recommendation or execution instruction. The correct standard is a service that
exposes uncertainty, limits harm, fails safely and leaves the bounded agent loop evidence that another engineer or analyst can replay.
