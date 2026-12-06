# Research document retrieval and investment research assistants

Vale & Harrow is building **sourced research retrieval** because the most relevant passage is permitted but belongs to another client scope must not disappear behind fluent output. For sourced research retrieval, the practical question is not whether a model can describe the work. For sourced research retrieval, the firm must repeat
the tested decision, expose missing evidence and name the human owner of any consequential next step.

## The mechanism in executable form

A research assistant is an attributed view over an approved archive. Access filtering and as-of logic happen before prose assembly.

```python
def eligible_passages(passages, scope, as_of):
    return [
        passage for passage in passages
        if passage["scope"] == scope
        and passage["permitted"]
        and not passage["superseded"]
        and passage["published_on"] <= as_of
    ]
```

The assistant can rank these sources, but relevance never promotes a document from another client or future date. Source ids and dates remain beside the selected text. If the eligible list is empty, the answer is an abstention with a reason rather than a fluent archive-like guess.

The Master answer card sorts on relevance and id, limits source count and exposes distinct claim keys. Human review is required for both supported and abstained outputs: the analyst owns interpretation and the assistant only accelerates navigation. A citation is evidence about the stated passage, not an endorsement of the company's future.

## How the firm applies this mechanism

Sourced research retrieval applies AI to a concrete private-wealth research artefact. For sourced research retrieval, the input remains tied to a company, client, source, period, unit and permission context. In sourced research retrieval, generated language may propose structure or prose, but deterministic values and verified records define the result. A polished sourced research retrieval note is never allowed to replace the data that a reviewer can inspect. The decisive rule is to filter access, scope and date before selecting archive passages. For sourced research retrieval, that sentence is deliberately operational: it names the state or value
that must be checked before the output can advance.

## A failure to inject, not ignore

Consider this case in a test fixture: **The most relevant passage is permitted but belongs to another client scope**. The expected outcome is **Exclude it even when the wording matches**. For sourced research retrieval, the fixture should fail if an implementation returns a default success, hides the exception, or carries on
with an unrelated record. For this sourced research retrieval case, capture the minimum metadata needed to reproduce it, but not the private payload.
The exact sourced research retrieval test value `2` belongs in the
fixture or policy configuration, so a changed threshold is reviewed instead of being rediscovered in prose.

The analyst-facing evidence for sourced research retrieval keeps source dates and units beside material claims. It distinguishes a computed sourced research retrieval historical value from a scenario or an interpretation, and it records what could not be verified. For sourced research retrieval, client scope is a hard partition. A useful sourced research retrieval finding for one family must not be reused in another family's report simply because the investment topic is similar.

## The Master decision in this lesson

Build a sourced answer card for the firm's research assistant. Implement `assess_e6_2(query)`. It has
`question`, `as_of`, `scope`, `passages` and `max_sources`. Each passage has `id`, `scope`, `published_on`,
`permitted`, `superseded`, `text`, `claim_keys` and `relevance`. Select only permitted, current-scope passages no
later than `as_of` and not superseded, then sort descending relevance and id. Return `answer_ids`, `citations`,
`claim_keys`, `abstained`, `reason`, `scope` and `human_review_required`. An answer is formed only when at least one
selected passage exists; content remains research text and citations preserve dates. Limit sources by max_sources.
Never allow one cited passage to represent another scope or a future date.

In the sourced research retrieval task, first validate the typed input. Then apply the sourced research retrieval mechanism, rather than a universal
average or quality score. For sourced research retrieval, return fields that expose the result, exception, provenance and decision boundary.
The expected sourced research retrieval success and failure are both useful evidence for the named review.

## Review discipline and limits

The checks for sourced research retrieval include a normal route, an exact boundary, a denied or conflicting route, a malformed type and
input preservation. For sourced research retrieval, this combination prevents the central example from concealing caller mutation,
boolean coercion or an altered identifier. In sourced research retrieval, deterministic ordering lets another engineer compare the
trace or rerun the fixture.

## The professional boundary

The most consequential limit in sourced research retrieval is that the mechanism sees only the supplied records and policy version.
A firm reviewing sourced research retrieval must sample real outcomes, review exceptions and convert significant failures into regression
fixtures. A historical sourced research retrieval pass or successful fixture is research and operating evidence for this workflow, not a forecast,
suitability determination, client recommendation or execution instruction. The correct standard is a service that
exposes uncertainty, limits harm, fails safely and leaves sourced research retrieval evidence that another engineer or analyst can replay.
