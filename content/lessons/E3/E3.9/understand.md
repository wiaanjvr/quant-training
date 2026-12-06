# Advanced RAG

## The research-archive problem

A current-view question retrieves a reversed 2017 note, while a two-company margin comparison retrieves only one company. Advanced RAG adds controlled query decomposition, iterative retrieval and temporal awareness without pretending those extra steps are free.

This lesson builds a temporal multi-hop plan, where the model sees only the evidence the retrieval layer is willing to place behind a named source ID. The temporal multi-hop plan starts from companies, metric, period, as-of date, permissions and dated records; after one constraint-preserving subquery per company is retrieved through active and as-of filters, the system must still distinguish a supported claim from missing evidence. That separation exposes a 2017 thesis answering a current-view question or one company completing a two-company comparison and lets the firm stop at the responsible boundary instead of rewriting the answer prompt blindly.

## The mechanism

Query rewriting normalises or expands a question while preserving exact identifiers and constraints. Decomposition separates a multi-part question into independently retrievable subquestions. Multi-hop retrieval uses a supported intermediate fact to issue a later query. Temporal RAG stores effective, issued and superseded dates, and an as-of query excludes documents unavailable then or no longer valid now.

The mechanism can be inspected with a deterministic miniature. The sandbox exercises the temporal multi-hop plan without a network, so per-entity coverage, temporal correctness, complete-comparison rate and hop failures can be inspected independently of a provider's prose.

```python
documents = [
    {"id":"old", "company":"BRW", "year":2017, "status":"superseded", "view":"positive"},
    {"id":"new", "company":"BRW", "year":2021, "status":"active", "view":"withdrawn"},
]
current = [row for row in documents if row["company"]=="BRW" and row["status"]=="active"]
as_of_2018 = [row for row in documents if row["year"] <= 2018]
print(current, [row["id"] for row in as_of_2018])
```

Run the temporal multi-hop plan and predict the trace before reading the output. The request starts with companies, metric, period, as-of date, permissions and dated records. Follow the exact point where one constraint-preserving subquery per company is retrieved through active and as-of filters, then identify the selected IDs, scores, metrics or state that another analyst can use to diagnose the run.

## Follow the evidence through the pipeline

For temporal multi-hop plan, the decisive trust transition is the point where one constraint-preserving subquery per company is retrieved through active and as-of filters. Preserve the source, version and permission attributes required by the temporal multi-hop plan. A similar-looking record is not eligible for temporal multi-hop plan unless the date, access and task fields survive the operation that produces per-entity coverage, temporal correctness, complete-comparison rate and hop failures. Keep those constraints beside the trace for temporal multi-hop plan; a later prompt cannot recreate lost eligibility or source metadata.

The useful experiment is superseded status, missing evidence for one company, an additional retrieval hop and a lost period. In particular, verify a 2017 thesis answering a current-view question or one company completing a two-company comparison. A releasable temporal multi-hop plan returns the IDs, per-entity coverage, temporal correctness, complete-comparison rate and hop failures value or abstention state needed to diagnose a 2017 thesis answering a current-view question or one company completing a two-company comparison. Rewording the answer cannot repair the specific temporal multi-hop plan failure shown by superseded status, missing evidence for one company, an additional retrieval hop and a lost period or a 2017 thesis answering a current-view question or one company completing a two-company comparison.

## Diagnose failures by layer

Use the following separation for investigation:

- source failure: required metadata, table structure or content version was not preserved;
- retrieval failure: an eligible relevant item was absent or a disallowed item entered the candidate universe;
- ranking or metric failure: the expected order or per-entity coverage, temporal correctness, complete-comparison rate and hop failures disagrees with the reviewed labels;
- use failure: an assembled passage, citation or generated claim is interpreted outside its evidence.

These states point to different fixes. Re-indexing is not the answer to an unsupported citation, and stronger wording is not the answer to a 2017 thesis answering a current-view question or one company completing a two-company comparison. Build a controlled case around superseded status, missing evidence for one company, an additional retrieval hop and a lost period for each layer that this lesson can affect.

## Evaluation, cost and governance

Prepare temporal and multi-company evidence cases before changing rewriting or hop limits. For this lesson, each row should record companies, metric, period, as-of date, permissions and dated records and the expected per-entity coverage, temporal correctness, complete-comparison rate and hop failures. Report per-entity coverage, temporal correctness, complete-comparison rate and hop failures by the query or slice that exercises superseded status, missing evidence for one company, an additional retrieval hop and a lost period; a familiar company average can conceal the lesson's actual failure.

Track subqueries, extra retrieval rounds and the added context from each supported entity. Expanding the temporal multi-hop plan may improve coverage while increasing subqueries, extra retrieval rounds and the added context from each supported entity, so the gain must be shown by the measured outcome. Any cached or indexed temporal multi-hop plan state must preserve the source, version and entitlement assumptions under which per-entity coverage, temporal correctness, complete-comparison rate and hop failures was calculated. The cheapest or fastest result is not eligible if a 2017 thesis answering a current-view question or one company completing a two-company comparison.

## Professional interpretation

A passing result shows that the temporal multi-hop plan met the declared evidence, filter, ranking or citation rules for the sampled corpus and version. multi-hop breadth does not repair an unsupported or denied intermediate source. Even a passing temporal multi-hop plan cannot make an incorrect or superseded source true, nor can its historical per-entity coverage, temporal correctness, complete-comparison rate and hop failures guarantee future documents or client outcomes.

Implement isolates the lesson's core operation. Apply exercises temporal multi-hop plan on a firm archive, while Master defends how per-entity coverage, temporal correctness, complete-comparison rate and hop failures and the failure state follow from the supplied evidence. The temporal multi-hop plan remains replayable research support because multi-hop breadth does not repair an unsupported or denied intermediate source; it is not autonomous advice or execution authority. It must never become autonomous advice or execution authority.
