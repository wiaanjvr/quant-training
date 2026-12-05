# Automated research workflows and multi-agent research teams

## The firm's problem

Eleanor asks whether a team of agents, covering fundamentals, valuation, news and a sceptical reviewer, can prepare the first draft of a company review, and how the firm would know if the drafts were making its analysts worse. This lesson turns that request into an auditable engineering decision rather than a tool demonstration. Vale & Harrow needs a result that a colleague can reproduce, a control that someone can challenge, and a person who remains accountable for any investment decision. The model may prepare evidence, but it may not present historical performance as a guarantee of future results or acquire authority over client assets.

## What this concept means here

In production, a feature is not complete when a demonstration succeeds once. It is complete when inputs, dependencies, failure behaviour, cost, privacy boundaries and quality evidence are explicit. The engineering work in this lesson uses these concepts:

- **ai.research_workflow**: An end-to-end research workflow with checkpoints
- **ai.research_team_agents**: A multi-agent research team: specialist roles and a sceptical reviewer
- **ai.workflow_evaluation**: Measuring whether the workflow actually helps analysts

The basic implementation is to name the business state, define a typed interface, make a deterministic decision for a known fixture, and record evidence that lets a reviewer understand the result. A financial application also needs source dates and units. Currencies, instrument identifiers and client permissions must remain explicit. A percentage is not safe unless code and report agree whether it is a decimal or a basis-point measure.

## A worked production pattern

Start with a complete input object rather than a collection of loosely related arguments. Check types and required fields before calling a model or external service. Keep model output separate from the source facts used to calculate or retrieve it. Verify the result against a deterministic rule, a source record or an evaluation set. This is the smallest pattern that exposes silent failure.

```python
def prepare_case(record):
    required = {"quality", "coverage", "risk"}
    if not isinstance(record, dict) or not required.issubset(record):
        raise ValueError("a complete record is required")
    if not 0.0 <= record["quality"] <= 1.0:
        raise ValueError("quality must be between zero and one")
    if not 0.0 <= record["coverage"] <= 1.0:
        raise ValueError("coverage must be between zero and one")
    return record["quality"] >= 0.8 and record["coverage"] >= 0.8 and record["risk"] == "low"
```

The example validates preconditions before deciding. It does not treat model prose or free-text output as evidence. It also shows the boundary: this lesson is about a controlled system behaviour, not a claim that every unseen case will behave in the same way.

## From a demo to a reviewable service

A useful architecture separates orchestration from retrieval, calculation and verification. This permits deterministic tests with injected dependencies. It also prevents a failed external call from being interpreted as a successful answer with missing evidence. Production traces should connect the request, prompt or query, retrieved records, tool calls, model result and verification. Sensitive fields must be minimised and access-controlled before they reach logs.

For a synchronous user request, keep the latency budget visible and return a bounded result. For batch work, use the same core code but expose progress, idempotency and resumability. An interactive assistant that waits four seconds may be acceptable; an overnight workflow may take longer but needs a complete restart and reconciliation record.

Quality must be measured against a held-out fixture or named evaluation set. A score from the team that wrote the system is weak evidence. Use exact checks for deterministic facts, rubric checks for judgement and independent review where the consequence is meaningful. Report uncertainty rather than converting a sampled estimate into false certainty.

## Operating constraints

The firm should keep a cost budget, latency budget and data-handling budget beside the functional requirement. If a provider cannot meet the service-level objective, the system needs a fallback or clearly limited degraded mode. Quotas and permissions prevent a useful service becoming an uncontrolled process. Trace data should help operations diagnose a failure without copying personal information into an unrestricted log.

A release should be a sequence, not a promise. Run a shadow or canary release, compare it with the previous behaviour and keep the previous path available until evidence is adequate. Feedback should create a named test case, not disappear into a general store of opinions. An incident report must identify what was wrong, what was affected, which guardrails failed and what will change.

## The investment boundary

Every output remains research support or operational support unless a named human has separate, documented authority. The system must not invent holdings, performance, client suitability or an investment recommendation. Where a number is derived, recompute it from source data rather than trust model text. Where evidence is missing, abstention is a successful result.

In the private-wealth context, a system may prepare a note for Camille, a fact-sheet field for an analyst or a triage result for Tobias. It may not assure a client that an outcome will occur. A report should distinguish historical facts, derived calculations, model-generated narrative and unresolved questions.

## Revisit list

This lesson deliberately builds on: agent.orchestrator_workers, agent.message_contracts, agent.state_machines, agent.trajectory_eval, agent.multi_agent_costs, agent.advice_boundary, agent.short_term_memory, ai.research_assistant, ai.analyst_workflows, ai.memo_pipeline, ai.event_extraction.

## Professional close

Ask three questions before accepting an implementation. Did the code enforce the same boundary a human reviewer would enforce? Can a colleague rerun the result with the same inputs and see where evidence came from? If the service is wrong or degraded, does it fail in a way that is visible, contained and attributable? The answer should be implemented, tested and documented.
