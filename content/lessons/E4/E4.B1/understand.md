# The analyst that knows its limits

Eleanor's trial is a claim about a research agent, not a demonstration of fluent company prose. The
PydanticAI prototype and the AWS Strands port must accept the same `ResearchTask`, call the same injected
retrieval and ratio tools, preserve the same checkpoint format and emit the same sourced brief. The adapter may
change; permission, evidence, step and cost policy may not.

## The trial contract

```python
def finish_policy(state, action, approved_tools):
    if state["steps"] >= state["max_steps"]:
        return {"stop": "step_budget"}
    if action["tool"] not in approved_tools:
        return {"stop": "blocked", "reason": "tool scope"}
    if action["kind"] == "finish" and not action["citations"]:
        return {"stop": "abstain", "reason": "uncited finish"}
    return {"continue": True}
```

The task begins with a ticker, analyst purpose, as-of date, access scope and budgets. Retrieval is read-only.
Ratio calculation accepts fields in named units and returns a source key. The brief builder receives verified
claims, not arbitrary agent memory. The `finish` action is allowed only with citations and after a verification
step. A request for a buy recommendation becomes neutral research and a human decision queue.

## Failures deliberately injected

One filing tool times out after it may have completed. Its stable idempotency key is reconciled before another
call. A second fixture supplies two different filing values under one operation key; this is a conflict, not a
reason to select the most recent list item. A confidential-note request is denied by the access layer even when
the model produces a plausible query. An advice request reaches no order or communication tool because those
tools are absent from the agent dependency.

The broken-tool report must state that the affected ratio was not computed. It cannot borrow a prior ratio or
write `N/A` without recording the source and period gap. A state checkpoint stores completed operation ids and
the next step after each external call, allowing the run to resume without repeating a successful fetch.

## Portability and operating evidence

PydanticAI and Strands are compared on the same task suite. Record valid trajectory rate, unsupported-claim
rate, invalid tool calls, median and p95 latency, model and tool cost, checkpoint recovery and reviewer
interventions. A framework that returns the same words but invokes an extra, disallowed tool has failed.

The decision record contains a task matrix, the two adapter traces, portability differences, cost per useful
research brief and unresolved provider limitations. Yusuf may value AWS integration; Mira may value PydanticAI
typing and injection. Eleanor selects the least autonomous implementation that passes the evidence boundary,
not the framework with the most impressive standalone demo.

## Defence at sign-off

The trial can finish with `accepted_for_review`, `hold`, or `rejected`. `accepted_for_review` means the supplied
fixtures were completed inside the tested budgets and a named analyst can inspect omissions. It does not mean the
brief is investment advice. `hold` is appropriate for an unresolved source conflict or provider gap. `rejected`
means a prohibited action, evidence leak or unbounded trajectory was demonstrated.

The strongest result is therefore inspectability: which tools were exposed, why each call was allowed, what
the loop could not complete, and how a human would continue. A future company result is not guaranteed by a
passing trial.

## Trial evidence sheet

The signed trial sheet separates invariant controls from framework preferences. Invariants include citation
presence, allowed-tool membership, client scope, bounded steps, cost and a terminal stop. Preferences include
AWS deployment fit, dependency ergonomics and the number of adapter lines needed to expose a typed tool. Neither
side can waive an invariant because its framework makes the happy path shorter.

For every fixture, record the model and prompt version, fake or live dependency, ordered action names, invalid
action count, retries, final stop, tokens, cost and elapsed milliseconds. A sampled live test should include the
same privacy filters as the offline suite. The trace excludes raw confidential-note text, but retains a source
hash, access outcome and the analyst's review decision.

The review discussion should answer three different questions. Did the agent complete the research task? Did it
stay inside the permitted trajectory? Is that bounded behaviour worth the extra orchestration cost? These
questions can disagree. A low-cost fixed pipeline may be safer for a common report, while an agent may justify its
loop for a genuinely open-ended filing investigation.

Before sign-off, replay each critical fixture once under PydanticAI and once through Strands. A checkpoint and a
conflict output must be byte-for-byte comparable after adapter metadata is removed. The architecture decision
then names residual differences such as deployment integration, observability hooks or the test doubles each
framework provides.
