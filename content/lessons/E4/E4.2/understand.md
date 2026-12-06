# Tool use with PydanticAI

Vale & Harrow is building **typed PydanticAI tools** because revenue is supplied as gbp thousands to a gbp millions tool must not disappear behind fluent output. For typed PydanticAI tools, the practical question is not whether a model can describe the work. For typed PydanticAI tools, the firm must repeat
the tested decision, expose missing evidence and name the human owner of any consequential next step.

## The mechanism in executable form

PydanticAI is useful here because a tool call is data with a schema before it is an execution. Northbridge's operating profit is in GBP millions and the revenue argument must be in the same unit.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class MarginRequest:
    source_id: str
    operating_profit_m: float
    revenue_m: float

def margin(request: MarginRequest):
    if request.revenue_m <= 0:
        raise ValueError("revenue must be positive")
    return {"source_id": request.source_id,
            "ratio": request.operating_profit_m / request.revenue_m}
```

A real agent sees a registered tool description, but the executable function remains narrow. Extra fields are an error. Thousands are not silently converted to millions. Permission failure is separate from valid JSON, and the function has no route to an email or order tool. In tests, inject a fake market or filing dependency and a fake model; the ratio logic is then tested without provider calls, and one test fixture can deliberately supply a boolean or `NaN`.

The Master task is a contract test for that boundary. It checks the exact numeric fields and unit label, rejects an unknown tool, computes the denominator-sensitive ratio, preserves source provenance and blocks an operation even when the model formed perfect-looking JSON.

## How the firm applies this mechanism

Typed pydanticai tools treats an agent as a controlled sequence of model proposals and deterministic actions. The decision space for typed PydanticAI tools is intentionally smaller than ordinary conversation. A planner working on typed PydanticAI tools may change the wording, but it cannot create a new tool, state transition or authority boundary. In typed PydanticAI tools, trace every model proposal to a validated result, and trace every tool result to the next agent state. The decisive rule is to validate the exact unit and argument schema before calling the tool. For typed PydanticAI tools, that sentence is deliberately operational: it names the state or value
that must be checked before the output can advance.

## A failure to inject, not ignore

Consider this case in a test fixture: **Revenue is supplied as GBP thousands to a GBP millions tool**. The expected outcome is **Block the unit mismatch before arithmetic**. For typed PydanticAI tools, the fixture should fail if an implementation returns a default success, hides the exception, or carries on
with an unrelated record. For this typed PydanticAI tools case, capture the minimum metadata needed to reproduce it, but not the private payload.
The exact typed PydanticAI tools test value `2` belongs in the
fixture or policy configuration, so a changed threshold is reviewed instead of being rediscovered in prose.

In typed PydanticAI tools, trajectory evidence preserves action order, tool permissions, stop state and any evidence that was not retrieved. For typed PydanticAI tools, a correct final paragraph reached through the wrong route is not a pass. In typed PydanticAI tools, a safe abstention can be better evidence than a polished unsupported finish because the analyst can see the missing work.

## The Master decision in this lesson

The Northbridge valuation prototype sent revenue in thousands to a tool that expected millions. Implement
`analyze_e4_2_master(invocation)` for a typed tool call. The invocation has `tool`, `units`, `source_id`, `args` and
`operation_allowed`. Support only `operating_margin` with numeric `operating_profit_m` and `revenue_m`, and
`debt_to_equity` with numeric `net_debt_m` and `equity_m`. Units must be `GBP_m`; a zero denominator, unknown tool,
disallowed operation or non-finite number blocks. Return `tool`, `result`, `units`, `source_id`, `status` and `reason`.
The result is a recomputed ratio with source provenance, not an investment interpretation.

In the typed PydanticAI tools task, first validate the typed input. Then apply the typed PydanticAI tools mechanism, rather than a universal
average or quality score. For typed PydanticAI tools, return fields that expose the result, exception, provenance and decision boundary.
The expected typed PydanticAI tools success and failure are both useful evidence for the named review.

## Review discipline and limits

The checks for typed PydanticAI tools include a normal route, an exact boundary, a denied or conflicting route, a malformed type and
input preservation. For typed PydanticAI tools, this combination prevents the central example from concealing caller mutation,
boolean coercion or an altered identifier. In typed PydanticAI tools, deterministic ordering lets another engineer compare the
trace or rerun the fixture.

## The professional boundary

The most consequential limit in typed PydanticAI tools is that the mechanism sees only the supplied records and policy version.
A firm reviewing typed PydanticAI tools must sample real outcomes, review exceptions and convert significant failures into regression
fixtures. A historical typed PydanticAI tools pass or successful fixture is research and operating evidence for this workflow, not a forecast,
suitability determination, client recommendation or execution instruction. The correct standard is a service that
exposes uncertainty, limits harm, fails safely and leaves typed PydanticAI tools evidence that another engineer or analyst can replay.
