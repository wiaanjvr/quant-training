# Vector databases

## The research-archive problem

A junior analyst asks about a listed company and receives a confidential client passage. The index contains both content, so retrieval must treat entitlement as a hard constraint rather than hope the generator behaves.

This lesson builds a permissioned vector-store transition, where the model sees only the evidence the retrieval layer is willing to place behind a named source ID. The permissioned vector-store transition starts from vector rows with access and version, entitlements, deleted IDs and active version; after deletion and access define the candidate universe before score-based top-k is selected, the system must still distinguish a supported claim from missing evidence. That separation exposes a deleted confidential vector remaining visible through a stale cache or old index and lets the firm stop at the responsible boundary instead of rewriting the answer prompt blindly.

## The mechanism

A vector store holds embeddings plus metadata and supports insert, update, delete and similarity query. Metadata filtering should be applied in a way that prevents inaccessible vectors from being considered. The index lifecycle tracks source version, tombstones old chunks and replays failed ingestion. Soft deletion alone is not enough if a stale object remains queryable.

The mechanism can be inspected with a deterministic miniature. The sandbox exercises the permissioned vector-store transition without a network, so permission canaries, deletion latency and fraction of results on the active version can be inspected independently of a provider's prose.

```python
records = [
    {"id": "r1", "text": "public market note", "access": "research"},
    {"id": "r2", "text": "client family note", "access": "client:VH-14"},
]

def permitted(items, entitlements):
    return [item for item in items if item["access"] in entitlements]

print([item["id"] for item in permitted(records, {"research"})])
```

Run the permissioned vector-store transition and predict the trace before reading the output. The request starts with vector rows with access and version, entitlements, deleted IDs and active version. Follow the exact point where deletion and access define the candidate universe before score-based top-k is selected, then identify the selected IDs, scores, metrics or state that another analyst can use to diagnose the run.

## Follow the evidence through the pipeline

For permissioned vector-store transition, the decisive trust transition is the point where deletion and access define the candidate universe before score-based top-k is selected. Preserve the source, version and permission attributes required by the permissioned vector-store transition. A similar-looking record is not eligible for permissioned vector-store transition unless the date, access and task fields survive the operation that produces permission canaries, deletion latency and fraction of results on the active version. Keep those constraints beside the trace for permissioned vector-store transition; a later prompt cannot recreate lost eligibility or source metadata.

The useful experiment is a confidential high scorer, an empty safe universe and a mixed old/new version result. In particular, verify a deleted confidential vector remaining visible through a stale cache or old index. A releasable permissioned vector-store transition returns the IDs, permission canaries, deletion latency and fraction of results on the active version value or abstention state needed to diagnose a deleted confidential vector remaining visible through a stale cache or old index. Rewording the answer cannot repair the specific permissioned vector-store transition failure shown by a confidential high scorer, an empty safe universe and a mixed old/new version result or a deleted confidential vector remaining visible through a stale cache or old index.

## Diagnose failures by layer

Use the following separation for investigation:

- source failure: required metadata, table structure or content version was not preserved;
- retrieval failure: an eligible relevant item was absent or a disallowed item entered the candidate universe;
- ranking or metric failure: the expected order or permission canaries, deletion latency and fraction of results on the active version disagrees with the reviewed labels;
- use failure: an assembled passage, citation or generated claim is interpreted outside its evidence.

These states point to different fixes. Re-indexing is not the answer to an unsupported citation, and stronger wording is not the answer to a deleted confidential vector remaining visible through a stale cache or old index. Build a controlled case around a confidential high scorer, an empty safe universe and a mixed old/new version result for each layer that this lesson can affect.

## Evaluation, cost and governance

Define deletion and confidentiality canaries before changing vector-store or filter settings. For this lesson, each row should record vector rows with access and version, entitlements, deleted IDs and active version and the expected permission canaries, deletion latency and fraction of results on the active version. Report permission canaries, deletion latency and fraction of results on the active version by the query or slice that exercises a confidential high scorer, an empty safe universe and a mixed old/new version result; a familiar company average can conceal the lesson's actual failure.

Track filter evaluation, safe candidate fill and the work of replacing raw, vector and cached copies. Expanding the permissioned vector-store transition may improve coverage while increasing filter evaluation, safe candidate fill and the work of replacing raw, vector and cached copies, so the gain must be shown by the measured outcome. Any cached or indexed permissioned vector-store transition state must preserve the source, version and entitlement assumptions under which permission canaries, deletion latency and fraction of results on the active version was calculated. The cheapest or fastest result is not eligible if a deleted confidential vector remaining visible through a stale cache or old index.

## Professional interpretation

A passing result shows that the permissioned vector-store transition met the declared evidence, filter, ranking or citation rules for the sampled corpus and version. a correct similarity index is still unsafe if lifecycle and entitlement controls fail. Even a passing permissioned vector-store transition cannot make an incorrect or superseded source true, nor can its historical permission canaries, deletion latency and fraction of results on the active version guarantee future documents or client outcomes.

Implement isolates the lesson's core operation. Apply exercises permissioned vector-store transition on a firm archive, while Master defends how permission canaries, deletion latency and fraction of results on the active version and the failure state follow from the supplied evidence. The permissioned vector-store transition remains replayable research support because a correct similarity index is still unsafe if lifecycle and entitlement controls fail; it is not autonomous advice or execution authority. It must never become autonomous advice or execution authority.
