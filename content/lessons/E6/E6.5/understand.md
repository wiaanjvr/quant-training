# Financial news analysis

Vale & Harrow is building **financial news triage** because two copies share a hash but report different affected companies must not disappear behind fluent output. For financial news triage, the practical question is not whether a model can describe the work. For financial news triage, the firm must repeat
the tested decision, expose missing evidence and name the human owner of any consequential next step.

## The mechanism in executable form

A news pipeline turns articles into deduplicated, entity-linked events. It does not turn recency into an investment signal.

```python
def triage(article, holdings, as_of_hour, max_age, source_floor):
    age = as_of_hour - article["published_hour"]
    return "review" if (
        age > max_age
        or article["source_reliability"] < source_floor
        or article["entity_id"] not in holdings
    ) else "candidate"
```

An exact hash duplicate creates one event. A second story with the same hash but changed entity, headline or materiality is a source conflict. Candidate means “worth analyst review”, not “trade”. A future publication time must also be questioned; timestamps are not silently clamped.

The Master feed distinguishes duplicates, conflicts, stale stories, low-trust sources and issuers outside the holdings list. Every event preserves source id and receives `not_a_signal`. News can direct an inquiry and explain context. It does not demonstrate future investment performance.

## How the firm applies this mechanism

Financial news triage applies AI to a concrete private-wealth research artefact. For financial news triage, the input remains tied to a company, client, source, period, unit and permission context. In financial news triage, generated language may propose structure or prose, but deterministic values and verified records define the result. A polished financial news triage note is never allowed to replace the data that a reviewer can inspect. The decisive rule is to deduplicate articles and review recency, entity and source without calling news a signal. For financial news triage, that sentence is deliberately operational: it names the state or value
that must be checked before the output can advance.

## A failure to inject, not ignore

Consider this case in a test fixture: **Two copies share a hash but report different affected companies**. The expected outcome is **Raise a source conflict**. For financial news triage, the fixture should fail if an implementation returns a default success, hides the exception, or carries on
with an unrelated record. For this financial news triage case, capture the minimum metadata needed to reproduce it, but not the private payload.
The exact financial news triage test value `6` belongs in the
fixture or policy configuration, so a changed threshold is reviewed instead of being rediscovered in prose.

The analyst-facing evidence for financial news triage keeps source dates and units beside material claims. It distinguishes a computed financial news triage historical value from a scenario or an interpretation, and it records what could not be verified. For financial news triage, client scope is a hard partition. A useful financial news triage finding for one family must not be reused in another family's report simply because the investment topic is similar.

## The Master decision in this lesson

Implement the cautious news pipeline in `assess_e6_5(feed)`. It contains `articles`, `holdings`,
`as_of_hour`, `max_age_hours` and `source_threshold`. Each article has `id`, `hash`, `entity_id`, `headline`,
`published_hour`, `source_reliability`, `materiality_score` and `source_id`. Drop exact duplicate hashes, retaining
the earliest article id. Mark `review` when age exceeds max age, source reliability misses threshold or entity is not
in holdings. Otherwise mark `candidate`. Candidate items must not be called trading signals. Return `events`,
`duplicates`, `review_ids`, `candidate_ids`, `source_conflicts` and `triage_summary`. Two non-identical ids with the
same hash and different materiality/entity fields are a source conflict.

In the financial news triage task, first validate the typed input. Then apply the financial news triage mechanism, rather than a universal
average or quality score. For financial news triage, return fields that expose the result, exception, provenance and decision boundary.
The expected financial news triage success and failure are both useful evidence for the named review.

## Review discipline and limits

The checks for financial news triage include a normal route, an exact boundary, a denied or conflicting route, a malformed type and
input preservation. For financial news triage, this combination prevents the central example from concealing caller mutation,
boolean coercion or an altered identifier. In financial news triage, deterministic ordering lets another engineer compare the
trace or rerun the fixture.

## The professional boundary

The most consequential limit in financial news triage is that the mechanism sees only the supplied records and policy version.
A firm reviewing financial news triage must sample real outcomes, review exceptions and convert significant failures into regression
fixtures. A historical financial news triage pass or successful fixture is research and operating evidence for this workflow, not a forecast,
suitability determination, client recommendation or execution instruction. The correct standard is a service that
exposes uncertainty, limits harm, fails safely and leaves financial news triage evidence that another engineer or analyst can replay.
