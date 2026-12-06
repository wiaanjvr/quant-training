# Context construction

## The research-archive problem

The right passage was retrieved ninth, behind near duplicates, and the answer invents a citation. Search quality is necessary but insufficient; context construction must select, order, budget and enforce evidence use.

This lesson builds a grounded-context assembly, where the model sees only the evidence the retrieval layer is willing to place behind a named source ID. The grounded-context assembly starts from candidate passages, token budget, output reserve, answer citations and a required fact; after duplicate text is removed, evidence fits the budget and citations are validated before answer release, the system must still distinguish a supported claim from missing evidence. That separation exposes a known citation ID attached to a passage that does not contain the claimed current fee and lets the firm stop at the responsible boundary instead of rewriting the answer prompt blindly.

## The mechanism

Context assembly deduplicates candidate chunks, ranks by relevance and coverage, reserves output tokens, groups content by source and places decisive evidence where it is likely to be used. Citation enforcement accepts an answer only when every material claim points to an actual assembled passage and the passage supports it. Abstention is the correct result when evidence is absent, inaccessible or contradictory.

The mechanism can be inspected with a deterministic miniature. The sandbox exercises the grounded-context assembly without a network, so citation-ID validity, semantic support, abstention correctness and evidence coverage can be inspected independently of a provider's prose.

```python
def assemble(candidates, token_budget, seen=None):
    selected, used, seen = [], 0, set() if seen is None else seen
    for row in candidates:
        key = row.get("source_id")
        if not key or key in seen or used + row["tokens"] > token_budget:
            continue
        selected.append(row); seen.add(key); used += row["tokens"]
    return selected, used

rows = [{"source_id":"A","tokens":40}, {"source_id":"A","tokens":35}, {"source_id":"B","tokens":50}]
print(assemble(rows, 90))
```

Run the grounded-context assembly and predict the trace before reading the output. The request starts with candidate passages, token budget, output reserve, answer citations and a required fact. Follow the exact point where duplicate text is removed, evidence fits the budget and citations are validated before answer release, then identify the selected IDs, scores, metrics or state that another analyst can use to diagnose the run.

## Follow the evidence through the pipeline

For grounded-context assembly, the decisive trust transition is the point where duplicate text is removed, evidence fits the budget and citations are validated before answer release. Preserve the source, version and permission attributes required by the grounded-context assembly. A similar-looking record is not eligible for grounded-context assembly unless the date, access and task fields survive the operation that produces citation-ID validity, semantic support, abstention correctness and evidence coverage. Keep those constraints beside the trace for grounded-context assembly; a later prompt cannot recreate lost eligibility or source metadata.

The useful experiment is no citation, an invented ID, duplicate text with different sources and conflicting facts. In particular, verify a known citation ID attached to a passage that does not contain the claimed current fee. A releasable grounded-context assembly returns the IDs, citation-ID validity, semantic support, abstention correctness and evidence coverage value or abstention state needed to diagnose a known citation ID attached to a passage that does not contain the claimed current fee. Rewording the answer cannot repair the specific grounded-context assembly failure shown by no citation, an invented ID, duplicate text with different sources and conflicting facts or a known citation ID attached to a passage that does not contain the claimed current fee.

## Diagnose failures by layer

Use the following separation for investigation:

- source failure: required metadata, table structure or content version was not preserved;
- retrieval failure: an eligible relevant item was absent or a disallowed item entered the candidate universe;
- ranking or metric failure: the expected order or citation-ID validity, semantic support, abstention correctness and evidence coverage disagrees with the reviewed labels;
- use failure: an assembled passage, citation or generated claim is interpreted outside its evidence.

These states point to different fixes. Re-indexing is not the answer to an unsupported citation, and stronger wording is not the answer to a known citation ID attached to a passage that does not contain the claimed current fee. Build a controlled case around no citation, an invented ID, duplicate text with different sources and conflicting facts for each layer that this lesson can affect.

## Evaluation, cost and governance

Label citation support and abstention cases before adjusting context order or token budgets. For this lesson, each row should record candidate passages, token budget, output reserve, answer citations and a required fact and the expected citation-ID validity, semantic support, abstention correctness and evidence coverage. Report citation-ID validity, semantic support, abstention correctness and evidence coverage by the query or slice that exercises no citation, an invented ID, duplicate text with different sources and conflicting facts; a familiar company average can conceal the lesson's actual failure.

Track selected input tokens, output reserve and claim-support checking. Expanding the grounded-context assembly may improve coverage while increasing selected input tokens, output reserve and claim-support checking, so the gain must be shown by the measured outcome. Any cached or indexed grounded-context assembly state must preserve the source, version and entitlement assumptions under which citation-ID validity, semantic support, abstention correctness and evidence coverage was calculated. The cheapest or fastest result is not eligible if a known citation ID attached to a passage that does not contain the claimed current fee.

## Professional interpretation

A passing result shows that the grounded-context assembly met the declared evidence, filter, ranking or citation rules for the sampled corpus and version. valid citation syntax still requires passage support, source review and temporal correctness. Even a passing grounded-context assembly cannot make an incorrect or superseded source true, nor can its historical citation-ID validity, semantic support, abstention correctness and evidence coverage guarantee future documents or client outcomes.

Implement isolates the lesson's core operation. Apply exercises grounded-context assembly on a firm archive, while Master defends how citation-ID validity, semantic support, abstention correctness and evidence coverage and the failure state follow from the supplied evidence. The grounded-context assembly remains replayable research support because valid citation syntax still requires passage support, source review and temporal correctness; it is not autonomous advice or execution authority. It must never become autonomous advice or execution authority.
