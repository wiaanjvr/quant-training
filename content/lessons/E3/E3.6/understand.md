# Hybrid search and reranking

## The research-archive problem

A search for ticker `BRW` returns notes about breweries. Dense embeddings understand themes but do not guarantee exact symbols, product names or client IDs. Vale & Harrow needs lexical precision plus semantic recall.

This lesson builds a hybrid lexical-dense fusion, where the model sees only the evidence the retrieval layer is willing to place behind a named source ID. The hybrid lexical-dense fusion starts from lexical ranks for exact terms, dense ranks for semantic similarity and a fusion constant; after reciprocal-rank contributions are combined without mixing incomparable raw scores, the system must still distinguish a supported claim from missing evidence. That separation exposes the ticker `BRW` losing to brewery text because dense similarity replaced exact matching and lets the firm stop at the responsible boundary instead of rewriting the answer prompt blindly.

## The mechanism

BM25 scores documents from term frequency, inverse document frequency and a length normalisation. Hybrid retrieval runs lexical and dense candidates, then combines ranks with reciprocal rank fusion: a candidate gains $1/(c + r)$ for each list, where $r$ is its rank and $c$ is a small constant. A cross-encoder reranker scores a query and each candidate together, allowing more interaction at the cost of extra latency.

The mechanism can be inspected with a deterministic miniature. The sandbox exercises the hybrid lexical-dense fusion without a network, so exact-identifier recall, broad paraphrase recall and reranked evidence order can be inspected independently of a provider's prose.

```python
def rrf(rank_a, rank_b, c=60):
    lists = [rank_a, rank_b]
    ids = set().union(*map(set, lists))
    return sorted(ids, key=lambda item: -sum(1/(c+rank+1)
                    for rank_list in lists for rank,item_ in enumerate(rank_list)
                    if item_ == item))

print(rrf(["BRW-1", "BRW-2"], ["BRW-2", "BRW-1"]))
```

Run the hybrid lexical-dense fusion and predict the trace before reading the output. The request starts with lexical ranks for exact terms, dense ranks for semantic similarity and a fusion constant. Follow the exact point where reciprocal-rank contributions are combined without mixing incomparable raw scores, then identify the selected IDs, scores, metrics or state that another analyst can use to diagnose the run.

## Follow the evidence through the pipeline

For hybrid lexical-dense fusion, the decisive trust transition is the point where reciprocal-rank contributions are combined without mixing incomparable raw scores. Preserve the source, version and permission attributes required by the hybrid lexical-dense fusion. A similar-looking record is not eligible for hybrid lexical-dense fusion unless the date, access and task fields survive the operation that produces exact-identifier recall, broad paraphrase recall and reranked evidence order. Keep those constraints beside the trace for hybrid lexical-dense fusion; a later prompt cannot recreate lost eligibility or source metadata.

The useful experiment is one list empty, an ID missing from a list and two candidates tied on fused score. In particular, verify the ticker `BRW` losing to brewery text because dense similarity replaced exact matching. A releasable hybrid lexical-dense fusion returns the IDs, exact-identifier recall, broad paraphrase recall and reranked evidence order value or abstention state needed to diagnose the ticker `BRW` losing to brewery text because dense similarity replaced exact matching. Rewording the answer cannot repair the specific hybrid lexical-dense fusion failure shown by one list empty, an ID missing from a list and two candidates tied on fused score or the ticker `BRW` losing to brewery text because dense similarity replaced exact matching.

## Diagnose failures by layer

Use the following separation for investigation:

- source failure: required metadata, table structure or content version was not preserved;
- retrieval failure: an eligible relevant item was absent or a disallowed item entered the candidate universe;
- ranking or metric failure: the expected order or exact-identifier recall, broad paraphrase recall and reranked evidence order disagrees with the reviewed labels;
- use failure: an assembled passage, citation or generated claim is interpreted outside its evidence.

These states point to different fixes. Re-indexing is not the answer to an unsupported citation, and stronger wording is not the answer to the ticker `BRW` losing to brewery text because dense similarity replaced exact matching. Build a controlled case around one list empty, an ID missing from a list and two candidates tied on fused score for each layer that this lesson can affect.

## Evaluation, cost and governance

Hold out exact-ticker and paraphrase cases before changing BM25, fusion or reranking weights. For this lesson, each row should record lexical ranks for exact terms, dense ranks for semantic similarity and a fusion constant and the expected exact-identifier recall, broad paraphrase recall and reranked evidence order. Report exact-identifier recall, broad paraphrase recall and reranked evidence order by the query or slice that exercises one list empty, an ID missing from a list and two candidates tied on fused score; a familiar company average can conceal the lesson's actual failure.

Track two candidate searches, fusion and the bounded cross-encoder rerank pool. Expanding the hybrid lexical-dense fusion may improve coverage while increasing two candidate searches, fusion and the bounded cross-encoder rerank pool, so the gain must be shown by the measured outcome. Any cached or indexed hybrid lexical-dense fusion state must preserve the source, version and entitlement assumptions under which exact-identifier recall, broad paraphrase recall and reranked evidence order was calculated. The cheapest or fastest result is not eligible if the ticker `BRW` losing to brewery text because dense similarity replaced exact matching.

## Professional interpretation

A passing result shows that the hybrid lexical-dense fusion met the declared evidence, filter, ranking or citation rules for the sampled corpus and version. a reranker can reorder supplied IDs but cannot recover a document omitted by both searches. Even a passing hybrid lexical-dense fusion cannot make an incorrect or superseded source true, nor can its historical exact-identifier recall, broad paraphrase recall and reranked evidence order guarantee future documents or client outcomes.

Implement isolates the lesson's core operation. Apply exercises hybrid lexical-dense fusion on a firm archive, while Master defends how exact-identifier recall, broad paraphrase recall and reranked evidence order and the failure state follow from the supplied evidence. The hybrid lexical-dense fusion remains replayable research support because a reranker can reorder supplied IDs but cannot recover a document omitted by both searches; it is not autonomous advice or execution authority. It must never become autonomous advice or execution authority.
