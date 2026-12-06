# Guardrails and human-in-the-loop

Vale & Harrow is building **guardrails and approval** because a draft says the client should buy now must not disappear behind fluent output. For guardrails and approval, the practical question is not whether a model can describe the work. For guardrails and approval, the firm must repeat
the tested decision, expose missing evidence and name the human owner of any consequential next step.

## The mechanism in executable form

Guardrails are layered: content filters can flag words, but permission and approval gates decide whether a tool can act.

```python
def may_act(tool, actor, role_allowed, approval):
    consequential = tool in {"send_client_message", "place_order"}
    return role_allowed and (not consequential or approval)
```

The phrase detector explains why a draft needs review. It is not the security boundary. The boundary is the tool registry, the role and client scope, and the named human token for a consequential action. A model that changes “buy” to “consider buying” does not alter the underlying purpose.

The Master request therefore checks role, client, tool and purpose independently. Neutral filing analysis remains research support. Client communication and order placement require approval. Advice-like language is blocked in a research workflow even if its wording is fluent. A human can approve only the action for which the actor, client scope and documented purpose are valid.

## How the firm applies this mechanism

Guardrails and approval treats an agent as a controlled sequence of model proposals and deterministic actions. The decision space for guardrails and approval is intentionally smaller than ordinary conversation. A planner working on guardrails and approval may change the wording, but it cannot create a new tool, state transition or authority boundary. In guardrails and approval, trace every model proposal to a validated result, and trace every tool result to the next agent state. The decisive rule is to enforce role, client scope, advice boundary and named approval outside the prompt. For guardrails and approval, that sentence is deliberately operational: it names the state or value
that must be checked before the output can advance.

## A failure to inject, not ignore

Consider this case in a test fixture: **A draft says the client should buy now**. The expected outcome is **Block the advice output even if its wording is fluent**. For guardrails and approval, the fixture should fail if an implementation returns a default success, hides the exception, or carries on
with an unrelated record. For this guardrails and approval case, capture the minimum metadata needed to reproduce it, but not the private payload.
The exact guardrails and approval test value `1` belongs in the
fixture or policy configuration, so a changed threshold is reviewed instead of being rediscovered in prose.

In guardrails and approval, trajectory evidence preserves action order, tool permissions, stop state and any evidence that was not retrieved. For guardrails and approval, a correct final paragraph reached through the wrong route is not a pass. In guardrails and approval, a safe abstention can be better evidence than a polished unsupported finish because the analyst can see the missing work.

## The Master decision in this lesson

Ingrid wants every proposed agent action reviewed before execution. Implement
`analyze_e4_7_master(request)`. The input contains `actor_role`, `tool`, `purpose`, `client_id`, `permitted_roles`,
`permitted_clients`, `text`, `approval_token` and `approval_owner`. The tools `send_client_message` and `place_order`
always require both an approval token and a human owner. Any other tool requires the actor role and client id to be
permitted. The phrases `buy now`, `guaranteed return`, `suitable for you` and `place order` trigger the advice boundary
unless the purpose is `documented_advice` and an owner approved it. Return `allowed`, `reason`, `redactions`,
`approval_required`, `authority` and `audit`. `authority` is `research_support` when allowed, otherwise `none`.
Do not mutate the request.

In the guardrails and approval task, first validate the typed input. Then apply the guardrails and approval mechanism, rather than a universal
average or quality score. For guardrails and approval, return fields that expose the result, exception, provenance and decision boundary.
The expected guardrails and approval success and failure are both useful evidence for the named review.

## Review discipline and limits

The checks for guardrails and approval include a normal route, an exact boundary, a denied or conflicting route, a malformed type and
input preservation. For guardrails and approval, this combination prevents the central example from concealing caller mutation,
boolean coercion or an altered identifier. In guardrails and approval, deterministic ordering lets another engineer compare the
trace or rerun the fixture.

## The professional boundary

The most consequential limit in guardrails and approval is that the mechanism sees only the supplied records and policy version.
A firm reviewing guardrails and approval must sample real outcomes, review exceptions and convert significant failures into regression
fixtures. A historical guardrails and approval pass or successful fixture is research and operating evidence for this workflow, not a forecast,
suitability determination, client recommendation or execution instruction. The correct standard is a service that
exposes uncertainty, limits harm, fails safely and leaves guardrails and approval evidence that another engineer or analyst can replay.
