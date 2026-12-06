# Investment memo generation

Vale & Harrow is building **investment memo checking** because a thesis sentence is supported only by the model's reasoning must not disappear behind fluent output. For investment memo checking, the practical question is not whether a model can describe the work. For investment memo checking, the firm must repeat
the tested decision, expose missing evidence and name the human owner of any consequential next step.

## The mechanism in executable form

A memo pipeline fact-checks figures after drafting while preserving analyst ownership of the thesis.

```python
def fact_matches(draft_claim, source_fact):
    return (source_fact["verified"]
            and draft_claim["value"] == source_fact["value"]
            and draft_claim["unit"] == source_fact["unit"]
            and draft_claim["period"] == source_fact["period"])
```

Unit, period and source matter as much as the displayed number. An 80 GBP million fact is different from 80 GBP thousand and from an estimate for next year. A scenario and a thesis are not factual extraction results; the named analyst owns them and can reject the model's framing.

The Master memo reports matched claims and separate mismatches or unsupported claims. It preserves a thesis-boundary sentence and flags suitability as another decision. “Ready for review” means the draft is internally reconciled, not that the investment committee has accepted the argument or that any client action is suitable.

## How the firm applies this mechanism

Investment memo checking applies AI to a concrete private-wealth research artefact. For investment memo checking, the input remains tied to a company, client, source, period, unit and permission context. In investment memo checking, generated language may propose structure or prose, but deterministic values and verified records define the result. A polished investment memo checking note is never allowed to replace the data that a reviewer can inspect. The decisive rule is to reconcile every factual value, unit and period while the analyst owns scenarios and thesis. For investment memo checking, that sentence is deliberately operational: it names the state or value
that must be checked before the output can advance.

## A failure to inject, not ignore

Consider this case in a test fixture: **A thesis sentence is supported only by the model's reasoning**. The expected outcome is **Require the named analyst to own or revise it**. For investment memo checking, the fixture should fail if an implementation returns a default success, hides the exception, or carries on
with an unrelated record. For this investment memo checking case, capture the minimum metadata needed to reproduce it, but not the private payload.
The exact investment memo checking test value `1` belongs in the
fixture or policy configuration, so a changed threshold is reviewed instead of being rediscovered in prose.

The analyst-facing evidence for investment memo checking keeps source dates and units beside material claims. It distinguishes a computed investment memo checking historical value from a scenario or an interpretation, and it records what could not be verified. For investment memo checking, client scope is a hard partition. A useful investment memo checking finding for one family must not be reused in another family's report simply because the investment topic is similar.

## The Master decision in this lesson

Build the fact-check and analyst hand-off for an investment memo in `assess_e6_7(memo)`. Input has
`facts`, `draft`, `analyst`, `thesis_owner` and `requires_suitability`. Facts map stable keys to `value`, `unit`,
`period`, `source_id` and `verified`. Draft is a list of `key`, `value`, `unit`, `period`, `text` and
`claim_type` (`fact`, `scenario`, `thesis`). Fact claims must exactly match fact value, unit, period and verified
source. Scenario and thesis claims require the named analyst and `thesis_owner`. Return `ready_for_review`,
`matched_ids`, `mismatches`, `unsupported_ids`, `analyst_owner`, `thesis_boundary` and `requires_suitability`.
A source-aware draft is still not the investment committee's decision.

In the investment memo checking task, first validate the typed input. Then apply the investment memo checking mechanism, rather than a universal
average or quality score. For investment memo checking, return fields that expose the result, exception, provenance and decision boundary.
The expected investment memo checking success and failure are both useful evidence for the named review.

## Review discipline and limits

The checks for investment memo checking include a normal route, an exact boundary, a denied or conflicting route, a malformed type and
input preservation. For investment memo checking, this combination prevents the central example from concealing caller mutation,
boolean coercion or an altered identifier. In investment memo checking, deterministic ordering lets another engineer compare the
trace or rerun the fixture.

## The professional boundary

The most consequential limit in investment memo checking is that the mechanism sees only the supplied records and policy version.
A firm reviewing investment memo checking must sample real outcomes, review exceptions and convert significant failures into regression
fixtures. A historical investment memo checking pass or successful fixture is research and operating evidence for this workflow, not a forecast,
suitability determination, client recommendation or execution instruction. The correct standard is a service that
exposes uncertainty, limits harm, fails safely and leaves investment memo checking evidence that another engineer or analyst can replay.
