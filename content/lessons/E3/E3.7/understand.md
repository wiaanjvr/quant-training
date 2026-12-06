# Retrieval evaluation

## The research-archive problem

The chunk size changed and the demo now works. Tobias asks how many of the other analyst questions broke. A golden set measures that effect across retrieval and generation instead of rewarding one screenshot.

This lesson builds a golden-set retrieval report, where the model sees only the evidence the retrieval layer is willing to place behind a named source ID. The golden-set retrieval report starts from realistic query, ranked IDs, graded relevance, expected facts and a task slice; after Recall@k, MRR and nDCG are calculated per case and averaged across a held-out set, the system must still distinguish a supported claim from missing evidence. That separation exposes MRR improving for one demo while Recall@3 falls on multi-hop and table questions and lets the firm stop at the responsible boundary instead of rewriting the answer prompt blindly.

## The mechanism

For one query, Recall@k is the fraction of all relevant chunks found in the first k. Mean reciprocal rank averages $1/r$ for the first relevant result. Normalised discounted cumulative gain compares actual graded relevance, weighted by $1/\log_2(r+1)$, with the best possible ordering. A golden set pairs realistic questions with source-backed relevant IDs, graded relevance where useful, expected answer facts and slices such as ticker, date, access and multi-hop.

The mechanism can be inspected with a deterministic miniature. The sandbox exercises the golden-set retrieval report without a network, so macro Recall@k, MRR, nDCG, unsupported-claim rate, abstention quality and uncertainty can be inspected independently of a provider's prose.

```python
from math import log2

def recall_at_k(results, relevant, k):
    return len(set(results[:k]) & set(relevant)) / len(set(relevant))

def reciprocal_rank(results, relevant):
    for rank, doc_id in enumerate(results, 1):
        if doc_id in relevant:
            return 1 / rank
    return 0.0

def ndcg(results, gains, k):
    dcg = sum(gains.get(item, 0) / log2(rank+1)
              for rank,item in enumerate(results[:k], 1))
    ideal = sorted(gains.values(), reverse=True)[:k]
    idcg = sum(value/log2(rank+1) for rank,value in enumerate(ideal,1))
    return dcg/idcg if idcg else 0.0

print(recall_at_k(["A","X","B"], {"A","B"}, 2), reciprocal_rank(["X","A"], {"A"}), ndcg(["X","A"], {"A":2, "X":1}, 2))
```

Run the golden-set retrieval report and predict the trace before reading the output. The request starts with realistic query, ranked IDs, graded relevance, expected facts and a task slice. Follow the exact point where Recall@k, MRR and nDCG are calculated per case and averaged across a held-out set, then identify the selected IDs, scores, metrics or state that another analyst can use to diagnose the run.

## Follow the evidence through the pipeline

For golden-set retrieval report, the decisive trust transition is the point where Recall@k, MRR and nDCG are calculated per case and averaged across a held-out set. Preserve the source, version and permission attributes required by the golden-set retrieval report. A similar-looking record is not eligible for golden-set retrieval report unless the date, access and task fields survive the operation that produces macro Recall@k, MRR, nDCG, unsupported-claim rate, abstention quality and uncertainty. Keep those constraints beside the trace for golden-set retrieval report; a later prompt cannot recreate lost eligibility or source metadata.

The useful experiment is no relevant IDs, duplicate results, zero ideal nDCG and a low-sample metric slice. In particular, verify MRR improving for one demo while Recall@3 falls on multi-hop and table questions. A releasable golden-set retrieval report returns the IDs, macro Recall@k, MRR, nDCG, unsupported-claim rate, abstention quality and uncertainty value or abstention state needed to diagnose MRR improving for one demo while Recall@3 falls on multi-hop and table questions. Rewording the answer cannot repair the specific golden-set retrieval report failure shown by no relevant IDs, duplicate results, zero ideal nDCG and a low-sample metric slice or MRR improving for one demo while Recall@3 falls on multi-hop and table questions.

## Diagnose failures by layer

Use the following separation for investigation:

- source failure: required metadata, table structure or content version was not preserved;
- retrieval failure: an eligible relevant item was absent or a disallowed item entered the candidate universe;
- ranking or metric failure: the expected order or macro Recall@k, MRR, nDCG, unsupported-claim rate, abstention quality and uncertainty disagrees with the reviewed labels;
- use failure: an assembled passage, citation or generated claim is interpreted outside its evidence.

These states point to different fixes. Re-indexing is not the answer to an unsupported citation, and stronger wording is not the answer to MRR improving for one demo while Recall@3 falls on multi-hop and table questions. Build a controlled case around no relevant IDs, duplicate results, zero ideal nDCG and a low-sample metric slice for each layer that this lesson can affect.

## Evaluation, cost and governance

Lock the golden questions, relevance grades and expected facts before changing the retrieval configuration. For this lesson, each row should record realistic query, ranked IDs, graded relevance, expected facts and a task slice and the expected macro Recall@k, MRR, nDCG, unsupported-claim rate, abstention quality and uncertainty. Report macro Recall@k, MRR, nDCG, unsupported-claim rate, abstention quality and uncertainty by the query or slice that exercises no relevant IDs, duplicate results, zero ideal nDCG and a low-sample metric slice; a familiar company average can conceal the lesson's actual failure.

Track golden-set labelling plus repeated retrieval and generation evaluation runs. Expanding the golden-set retrieval report may improve coverage while increasing golden-set labelling plus repeated retrieval and generation evaluation runs, so the gain must be shown by the measured outcome. Any cached or indexed golden-set retrieval report state must preserve the source, version and entitlement assumptions under which macro Recall@k, MRR, nDCG, unsupported-claim rate, abstention quality and uncertainty was calculated. The cheapest or fastest result is not eligible if MRR improving for one demo while Recall@3 falls on multi-hop and table questions.

## Professional interpretation

A passing result shows that the golden-set retrieval report met the declared evidence, filter, ranking or citation rules for the sampled corpus and version. a metric pass on this corpus and version does not prove future answer quality. Even a passing golden-set retrieval report cannot make an incorrect or superseded source true, nor can its historical macro Recall@k, MRR, nDCG, unsupported-claim rate, abstention quality and uncertainty guarantee future documents or client outcomes.

Implement isolates the lesson's core operation. Apply exercises golden-set retrieval report on a firm archive, while Master defends how macro Recall@k, MRR, nDCG, unsupported-claim rate, abstention quality and uncertainty and the failure state follow from the supplied evidence. The golden-set retrieval report remains replayable research support because a metric pass on this corpus and version does not prove future answer quality; it is not autonomous advice or execution authority. It must never become autonomous advice or execution authority.
