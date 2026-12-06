# Planning and reflection

Vale & Harrow is building **plan and reflection** because a task's dependency is absent from the plan must not disappear behind fluent output. For plan and reflection, the practical question is not whether a model can describe the work. For plan and reflection, the firm must repeat
the tested decision, expose missing evidence and name the human owner of any consequential next step.

## The mechanism in executable form

Planning fails visibly at dependencies and budgets, so “reflection” is a verification task rather than a second unrestricted model loop.

```python
def ready_tasks(tasks, completed):
    return sorted(
        (task for task in tasks
         if task["state"] == "pending"
         and all(dep in completed for dep in task["depends_on"])),
        key=lambda task: (task["priority"], task["id"]),
    )
```

The deterministic scheduler selects the next whole task, not an arbitrary model preference. It spends from both step and monetary budgets. If a dependency is absent or cyclic, the plan becomes a dependency exception. A reflection step may mark evidence unverified, but it cannot erase the task cost or extend the agreed budget.

In the Master task the plan covers three retailers. The scheduler starts independent source tasks, waits for filing extraction before ratio calculation, and refuses to start a task that would exceed the remaining cost. Equal priorities are resolved by id so a repeated run produces the same trajectory. This controls the common failure where one company consumes the entire context window.

## How the firm applies this mechanism

Plan and reflection treats an agent as a controlled sequence of model proposals and deterministic actions. The decision space for plan and reflection is intentionally smaller than ordinary conversation. A planner working on plan and reflection may change the wording, but it cannot create a new tool, state transition or authority boundary. In plan and reflection, trace every model proposal to a validated result, and trace every tool result to the next agent state. The decisive rule is to schedule only dependency-ready work that fits step and cost budgets. For plan and reflection, that sentence is deliberately operational: it names the state or value
that must be checked before the output can advance.

## A failure to inject, not ignore

Consider this case in a test fixture: **A task's dependency is absent from the plan**. The expected outcome is **Report a dependency block, not another model retry**. For plan and reflection, the fixture should fail if an implementation returns a default success, hides the exception, or carries on
with an unrelated record. For this plan and reflection case, capture the minimum metadata needed to reproduce it, but not the private payload.
The exact plan and reflection test value `1` belongs in the
fixture or policy configuration, so a changed threshold is reviewed instead of being rediscovered in prose.

In plan and reflection, trajectory evidence preserves action order, tool permissions, stop state and any evidence that was not retrieved. For plan and reflection, a correct final paragraph reached through the wrong route is not a pass. In plan and reflection, a safe abstention can be better evidence than a polished unsupported finish because the analyst can see the missing work.

## The Master decision in this lesson

The three-retailer research plan must share work fairly. Implement `analyze_e4_3_master(plan)`.
`plan` contains `tasks`, `max_steps` and `max_cost_usd`. Each task has a unique `id`, `depends_on`, positive
`cost_usd`, `priority` and boolean `verified`. Tasks are available when every dependency has completed. Execute
available tasks in ascending `(priority, id)` order while both budgets permit the entire next task. A task with a
dependency not present is blocked. Return `completed`, `blocked`, `step_count`, `cost_usd`, `remaining_budget_usd` and
`stop_reason` (`complete`, `step_budget`, `cost_budget` or `dependency`). Verification is a required flag: an unverified
task completes but blocks final completion. Do not mutate the plan.

In the plan and reflection task, first validate the typed input. Then apply the plan and reflection mechanism, rather than a universal
average or quality score. For plan and reflection, return fields that expose the result, exception, provenance and decision boundary.
The expected plan and reflection success and failure are both useful evidence for the named review.

## Review discipline and limits

The checks for plan and reflection include a normal route, an exact boundary, a denied or conflicting route, a malformed type and
input preservation. For plan and reflection, this combination prevents the central example from concealing caller mutation,
boolean coercion or an altered identifier. In plan and reflection, deterministic ordering lets another engineer compare the
trace or rerun the fixture.

## The professional boundary

The most consequential limit in plan and reflection is that the mechanism sees only the supplied records and policy version.
A firm reviewing plan and reflection must sample real outcomes, review exceptions and convert significant failures into regression
fixtures. A historical plan and reflection pass or successful fixture is research and operating evidence for this workflow, not a forecast,
suitability determination, client recommendation or execution instruction. The correct standard is a service that
exposes uncertainty, limits harm, fails safely and leaves plan and reflection evidence that another engineer or analyst can replay.
