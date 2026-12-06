# RAG architecture: why retrieve at all

## The research-archive problem

Tobias asks what the firm concluded in 2019 and receives a fluent answer found in no note. A model trained on general text cannot infer a private archive. Retrieval-augmented generation supplies attributable candidates before generation.

This lesson builds a retrieve-then-generate trace, where the model sees only the evidence the retrieval layer is willing to place behind a named source ID. The retrieve-then-generate trace starts from question, archive rows, as-of year and trusted entitlements; after permitted passages are lexical-scored before any answer state is assigned, the system must still distinguish a supported claim from missing evidence. That separation exposes a general-model sentence labelled grounded although no archive ID was retrieved and lets the firm stop at the responsible boundary instead of rewriting the answer prompt blindly.

## The mechanism

A RAG request first normalises a question, retrieves passages from an external corpus and builds a context under a token budget. The model then answers from that bounded evidence, ideally with passage IDs and dates. The generated answer is not the retrieval result: search can miss, reranking can mis-order, context can crowd out evidence and generation can misstate a correctly retrieved passage.

The mechanism can be inspected with a deterministic miniature. The sandbox exercises the retrieve-then-generate trace without a network, so abstention count, grounded trace coverage and retrieval misses by query class can be inspected independently of a provider's prose.

```python
documents = {
    "N-2019-04": "Thesis: BRW margin pressure is cyclical.",
    "N-2021-11": "Thesis withdrawn after sustained share loss.",
}
query_terms = {"BRW", "margin"}
ranked = sorted(documents, key=lambda key:
                -sum(term.lower() in documents[key].lower() for term in query_terms))
print(ranked)
```

Run the retrieve-then-generate trace and predict the trace before reading the output. The request starts with question, archive rows, as-of year and trusted entitlements. Follow the exact point where permitted passages are lexical-scored before any answer state is assigned, then identify the selected IDs, scores, metrics or state that another analyst can use to diagnose the run.

## Follow the evidence through the pipeline

For retrieve-then-generate trace, the decisive trust transition is the point where permitted passages are lexical-scored before any answer state is assigned. Preserve the source, version and permission attributes required by the retrieve-then-generate trace. A similar-looking record is not eligible for retrieve-then-generate trace unless the date, access and task fields survive the operation that produces abstention count, grounded trace coverage and retrieval misses by query class. Keep those constraints beside the trace for retrieve-then-generate trace; a later prompt cannot recreate lost eligibility or source metadata.

The useful experiment is a query with no eligible match, an old passage and a high-score confidential note. In particular, verify a general-model sentence labelled grounded although no archive ID was retrieved. A releasable retrieve-then-generate trace returns the IDs, abstention count, grounded trace coverage and retrieval misses by query class value or abstention state needed to diagnose a general-model sentence labelled grounded although no archive ID was retrieved. Rewording the answer cannot repair the specific retrieve-then-generate trace failure shown by a query with no eligible match, an old passage and a high-score confidential note or a general-model sentence labelled grounded although no archive ID was retrieved.

## Diagnose failures by layer

Use the following separation for investigation:

- source failure: required metadata, table structure or content version was not preserved;
- retrieval failure: an eligible relevant item was absent or a disallowed item entered the candidate universe;
- ranking or metric failure: the expected order or abstention count, grounded trace coverage and retrieval misses by query class disagrees with the reviewed labels;
- use failure: an assembled passage, citation or generated claim is interpreted outside its evidence.

These states point to different fixes. Re-indexing is not the answer to an unsupported citation, and stronger wording is not the answer to a general-model sentence labelled grounded although no archive ID was retrieved. Build a controlled case around a query with no eligible match, an old passage and a high-score confidential note for each layer that this lesson can affect.

## Evaluation, cost and governance

Build the RAG trace evaluation set before changing retrieval thresholds or answer instructions. For this lesson, each row should record question, archive rows, as-of year and trusted entitlements and the expected abstention count, grounded trace coverage and retrieval misses by query class. Report abstention count, grounded trace coverage and retrieval misses by query class by the query or slice that exercises a query with no eligible match, an old passage and a high-score confidential note; a familiar company average can conceal the lesson's actual failure.

Track candidate retrieval and the bounded amount of evidence placed in context. Expanding the retrieve-then-generate trace may improve coverage while increasing candidate retrieval and the bounded amount of evidence placed in context, so the gain must be shown by the measured outcome. Any cached or indexed retrieve-then-generate trace state must preserve the source, version and entitlement assumptions under which abstention count, grounded trace coverage and retrieval misses by query class was calculated. The cheapest or fastest result is not eligible if a general-model sentence labelled grounded although no archive ID was retrieved.

## Professional interpretation

A passing result shows that the retrieve-then-generate trace met the declared evidence, filter, ranking or citation rules for the sampled corpus and version. a grounding trace supports research, not an oracle claim about the archive. Even a passing retrieve-then-generate trace cannot make an incorrect or superseded source true, nor can its historical abstention count, grounded trace coverage and retrieval misses by query class guarantee future documents or client outcomes.

Implement isolates the lesson's core operation. Apply exercises retrieve-then-generate trace on a firm archive, while Master defends how abstention count, grounded trace coverage and retrieval misses by query class and the failure state follow from the supplied evidence. The retrieve-then-generate trace remains replayable research support because a grounding trace supports research, not an oracle claim about the archive; it is not autonomous advice or execution authority. It must never become autonomous advice or execution authority.
