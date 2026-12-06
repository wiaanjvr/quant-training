# Company intelligence systems

Vale & Harrow is building **company entity resolution** because a reused ticker points to the same symbol on a different exchange must not disappear behind fluent output. For company entity resolution, the practical question is not whether a model can describe the work. For company entity resolution, the firm must repeat
the tested decision, expose missing evidence and name the human owner of any consequential next step.

## The mechanism in executable form

A company profile must preserve entity boundaries while detecting what changed. The legal entity identifier is stronger than a reused ticker.

```python
def resolve(previous, incoming):
    if incoming["lei"] and incoming["lei"] == previous["lei"]:
        return "lei"
    if (incoming["ticker"] == previous["ticker"]
            and incoming["exchange"] == previous["exchange"]):
        return "ticker_exchange"
    return "conflict"
```

Change detection compares named facts after identity resolution. “Employees rose from 400 to 420” is a sourced change; joining a subsidiary to its parent because both names contain the same word is not. A future filing date is blocked relative to the profile as-of date. A reviewed alias remains a specific mapping to an entity, not broad fuzzy-name permission.

The Master task exposes changed and unchanged facts, the resolution method and the update source. A conflict produces no merged facts. That makes the profile useful to analysts without quietly manufacturing continuity across restructurings, ticker reuse or listing changes.

## How the firm applies this mechanism

Company entity resolution applies AI to a concrete private-wealth research artefact. For company entity resolution, the input remains tied to a company, client, source, period, unit and permission context. In company entity resolution, generated language may propose structure or prose, but deterministic values and verified records define the result. A polished company entity resolution note is never allowed to replace the data that a reviewer can inspect. The decisive rule is to match LEI, then ticker plus exchange, while keeping conflicts unresolved. For company entity resolution, that sentence is deliberately operational: it names the state or value
that must be checked before the output can advance.

## A failure to inject, not ignore

Consider this case in a test fixture: **A reused ticker points to the same symbol on a different exchange**. The expected outcome is **Do not merge the profiles automatically**. For company entity resolution, the fixture should fail if an implementation returns a default success, hides the exception, or carries on
with an unrelated record. For this company entity resolution case, capture the minimum metadata needed to reproduce it, but not the private payload.
The exact company entity resolution test value `1` belongs in the
fixture or policy configuration, so a changed threshold is reviewed instead of being rediscovered in prose.

The analyst-facing evidence for company entity resolution keeps source dates and units beside material claims. It distinguishes a computed company entity resolution historical value from a scenario or an interpretation, and it records what could not be verified. For company entity resolution, client scope is a hard partition. A useful company entity resolution finding for one family must not be reused in another family's report simply because the investment topic is similar.

## The Master decision in this lesson

Maintain the living company profile in `assess_e6_3(update)`. It contains `previous`,
`incoming`, `aliases` and `as_of`. Previous and incoming have `entity_id`, `legal_name`, `ticker`, `exchange`,
`lei`, `facts`, `source_id` and `updated_on`. Resolve an entity by matching a non-empty LEI first, then matching
both ticker and exchange. No LEI and no unique ticker/exchange match is `conflict`. A resolved update returns
`entity_id`, `changed_facts`, `unchanged_facts`, `conflicts`, `resolved_by`, `source_id` and `profile_status`.
Facts are copied into the new profile only when both company and as-of checks permit; future updates are blocked.
An entity conflict never merges the two companies silently.

In the company entity resolution task, first validate the typed input. Then apply the company entity resolution mechanism, rather than a universal
average or quality score. For company entity resolution, return fields that expose the result, exception, provenance and decision boundary.
The expected company entity resolution success and failure are both useful evidence for the named review.

## Review discipline and limits

The checks for company entity resolution include a normal route, an exact boundary, a denied or conflicting route, a malformed type and
input preservation. For company entity resolution, this combination prevents the central example from concealing caller mutation,
boolean coercion or an altered identifier. In company entity resolution, deterministic ordering lets another engineer compare the
trace or rerun the fixture.

## The professional boundary

The most consequential limit in company entity resolution is that the mechanism sees only the supplied records and policy version.
A firm reviewing company entity resolution must sample real outcomes, review exceptions and convert significant failures into regression
fixtures. A historical company entity resolution pass or successful fixture is research and operating evidence for this workflow, not a forecast,
suitability determination, client recommendation or execution instruction. The correct standard is a service that
exposes uncertainty, limits harm, fails safely and leaves company entity resolution evidence that another engineer or analyst can replay.
