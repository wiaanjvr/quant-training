# Embedding models and similarity search

## The research-archive problem

Exact comparison across two million chunks takes eleven seconds. Analysts need sub-two-second search, but a faster index is only useful if recall and the difficult slices remain measurable.

This lesson builds a exact-versus-ANN search audit, where the model sees only the evidence the retrieval layer is willing to place behind a named source ID. The exact-versus-ANN search audit starts from query vector, indexed vectors, ANN candidate IDs and k; after exact cosine search supplies a reference while ANN recall is measured over the same query, the system must still distinguish a supported claim from missing evidence. That separation exposes ANN being called acceptable because it is fast although the second exact neighbour is absent and lets the firm stop at the responsible boundary instead of rewriting the answer prompt blindly.

## The mechanism

An embedding model maps text to a vector chosen through training. Exact nearest-neighbour search computes similarity to every vector and returns the best global order. Approximate nearest-neighbour indexes trade a little recall for speed: HNSW builds a navigable proximity graph, while IVF assigns vectors to coarse clusters and searches selected cells. Neither method makes semantic ranking truthful.

The mechanism can be inspected with a deterministic miniature. The sandbox exercises the exact-versus-ANN search audit without a network, so exact Recall@k of ANN candidates plus latency and tail-latency distribution can be inspected independently of a provider's prose.

```python
from math import sqrt

def cosine(a, b):
    if len(a) != len(b) or not a or not b:
        raise ValueError("matching non-empty vectors required")
    if not any(a) or not any(b):
        return None
    return sum(x*y for x,y in zip(a,b)) / sqrt(sum(x*x for x in a)*sum(y*y for y in b))

print(round(cosine([1, 0], [0.8, 0.6]), 2))
```

Run the exact-versus-ANN search audit and predict the trace before reading the output. The request starts with query vector, indexed vectors, ANN candidate IDs and k. Follow the exact point where exact cosine search supplies a reference while ANN recall is measured over the same query, then identify the selected IDs, scores, metrics or state that another analyst can use to diagnose the run.

## Follow the evidence through the pipeline

For exact-versus-ANN search audit, the decisive trust transition is the point where exact cosine search supplies a reference while ANN recall is measured over the same query. Preserve the source, version and permission attributes required by the exact-versus-ANN search audit. A similar-looking record is not eligible for exact-versus-ANN search audit unless the date, access and task fields survive the operation that produces exact Recall@k of ANN candidates plus latency and tail-latency distribution. Keep those constraints beside the trace for exact-versus-ANN search audit; a later prompt cannot recreate lost eligibility or source metadata.

The useful experiment is a zero vector, inconsistent dimensions, a near tie and no exact candidates. In particular, verify ANN being called acceptable because it is fast although the second exact neighbour is absent. A releasable exact-versus-ANN search audit returns the IDs, exact Recall@k of ANN candidates plus latency and tail-latency distribution value or abstention state needed to diagnose ANN being called acceptable because it is fast although the second exact neighbour is absent. Rewording the answer cannot repair the specific exact-versus-ANN search audit failure shown by a zero vector, inconsistent dimensions, a near tie and no exact candidates or ANN being called acceptable because it is fast although the second exact neighbour is absent.

## Diagnose failures by layer

Use the following separation for investigation:

- source failure: required metadata, table structure or content version was not preserved;
- retrieval failure: an eligible relevant item was absent or a disallowed item entered the candidate universe;
- ranking or metric failure: the expected order or exact Recall@k of ANN candidates plus latency and tail-latency distribution disagrees with the reviewed labels;
- use failure: an assembled passage, citation or generated claim is interpreted outside its evidence.

These states point to different fixes. Re-indexing is not the answer to an unsupported citation, and stronger wording is not the answer to ANN being called acceptable because it is fast although the second exact neighbour is absent. Build a controlled case around a zero vector, inconsistent dimensions, a near tie and no exact candidates for each layer that this lesson can affect.

## Evaluation, cost and governance

Create the exact-search reference set before selecting ANN parameters or candidate depth. For this lesson, each row should record query vector, indexed vectors, ANN candidate IDs and k and the expected exact Recall@k of ANN candidates plus latency and tail-latency distribution. Report exact Recall@k of ANN candidates plus latency and tail-latency distribution by the query or slice that exercises a zero vector, inconsistent dimensions, a near tie and no exact candidates; a familiar company average can conceal the lesson's actual failure.

Track full-vector comparison for reference and ANN index query/candidate expansion. Expanding the exact-versus-ANN search audit may improve coverage while increasing full-vector comparison for reference and ANN index query/candidate expansion, so the gain must be shown by the measured outcome. Any cached or indexed exact-versus-ANN search audit state must preserve the source, version and entitlement assumptions under which exact Recall@k of ANN candidates plus latency and tail-latency distribution was calculated. The cheapest or fastest result is not eligible if ANN being called acceptable because it is fast although the second exact neighbour is absent.

## Professional interpretation

A passing result shows that the exact-versus-ANN search audit met the declared evidence, filter, ranking or citation rules for the sampled corpus and version. ANN similarity recall says nothing by itself about factual truth or document recency. Even a passing exact-versus-ANN search audit cannot make an incorrect or superseded source true, nor can its historical exact Recall@k of ANN candidates plus latency and tail-latency distribution guarantee future documents or client outcomes.

Implement isolates the lesson's core operation. Apply exercises exact-versus-ANN search audit on a firm archive, while Master defends how exact Recall@k of ANN candidates plus latency and tail-latency distribution and the failure state follow from the supplied evidence. The exact-versus-ANN search audit remains replayable research support because ANN similarity recall says nothing by itself about factual truth or document recency; it is not autonomous advice or execution authority. It must never become autonomous advice or execution authority.
