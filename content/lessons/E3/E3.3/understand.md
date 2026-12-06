# Chunking

## The research-archive problem

A retrieved chunk begins with the lower half of an income statement and misses the column headings. Last year's revenue is reported as this year's. Chunking must preserve semantic and tabular context, not just meet a size.

This lesson builds a structure-aware chunk set, where the model sees only the evidence the retrieval layer is willing to place behind a named source ID. The structure-aware chunk set starts from document ID, date, access, prose sections and table rows with headings; after sections and rows are split while their source, period, unit and column context stay attached, the system must still distinguish a supported claim from missing evidence. That separation exposes a revenue value retained without the 2025/2024 GBP million headings and lets the firm stop at the responsible boundary instead of rewriting the answer prompt blindly.

## The mechanism

Fixed chunks split by token count; structural chunks follow headings and paragraphs; semantic chunks group locally related text. Overlap helps capture a boundary-spanning fact but duplicates content and top-k slots. A contextual header repeats document, section, company, period and source metadata. Tables are often kept as a row with headers, units and title rather than cut as raw flattened text.

The mechanism can be inspected with a deterministic miniature. The sandbox exercises the structure-aware chunk set without a network, so boundary recall, table-row retrieval, duplicate pressure and answer quality at a token budget can be inspected independently of a provider's prose.

```python
table = [
    ["metric", "2025 GBPm", "2024 GBPm"],
    ["Revenue", "128.4", "119.1"],
]

def row_chunks(rows, header):
    columns = rows[0]
    return [header + " | " + "; ".join(f"{c}={v}" for c,v in zip(columns,row))
            for row in rows[1:]]

print(row_chunks(table, "BRW income statement"))
```

Run the structure-aware chunk set and predict the trace before reading the output. The request starts with document ID, date, access, prose sections and table rows with headings. Follow the exact point where sections and rows are split while their source, period, unit and column context stay attached, then identify the selected IDs, scores, metrics or state that another analyst can use to diagnose the run.

## Follow the evidence through the pipeline

For structure-aware chunk set, the decisive trust transition is the point where sections and rows are split while their source, period, unit and column context stay attached. Preserve the source, version and permission attributes required by the structure-aware chunk set. A similar-looking record is not eligible for structure-aware chunk set unless the date, access and task fields survive the operation that produces boundary recall, table-row retrieval, duplicate pressure and answer quality at a token budget. Keep those constraints beside the trace for structure-aware chunk set; a later prompt cannot recreate lost eligibility or source metadata.

The useful experiment is a section larger than the cap, uneven table rows, boundary overlap and duplicate table facts. In particular, verify a revenue value retained without the 2025/2024 GBP million headings. A releasable structure-aware chunk set returns the IDs, boundary recall, table-row retrieval, duplicate pressure and answer quality at a token budget value or abstention state needed to diagnose a revenue value retained without the 2025/2024 GBP million headings. Rewording the answer cannot repair the specific structure-aware chunk set failure shown by a section larger than the cap, uneven table rows, boundary overlap and duplicate table facts or a revenue value retained without the 2025/2024 GBP million headings.

## Diagnose failures by layer

Use the following separation for investigation:

- source failure: required metadata, table structure or content version was not preserved;
- retrieval failure: an eligible relevant item was absent or a disallowed item entered the candidate universe;
- ranking or metric failure: the expected order or boundary recall, table-row retrieval, duplicate pressure and answer quality at a token budget disagrees with the reviewed labels;
- use failure: an assembled passage, citation or generated claim is interpreted outside its evidence.

These states point to different fixes. Re-indexing is not the answer to an unsupported citation, and stronger wording is not the answer to a revenue value retained without the 2025/2024 GBP million headings. Build a controlled case around a section larger than the cap, uneven table rows, boundary overlap and duplicate table facts for each layer that this lesson can affect.

## Evaluation, cost and governance

Freeze chunk-boundary and table cases before tuning overlap, size or structural splitting. For this lesson, each row should record document ID, date, access, prose sections and table rows with headings and the expected boundary recall, table-row retrieval, duplicate pressure and answer quality at a token budget. Report boundary recall, table-row retrieval, duplicate pressure and answer quality at a token budget by the query or slice that exercises a section larger than the cap, uneven table rows, boundary overlap and duplicate table facts; a familiar company average can conceal the lesson's actual failure.

Track token count after overlap and the context slots occupied by repeated headers. Expanding the structure-aware chunk set may improve coverage while increasing token count after overlap and the context slots occupied by repeated headers, so the gain must be shown by the measured outcome. Any cached or indexed structure-aware chunk set state must preserve the source, version and entitlement assumptions under which boundary recall, table-row retrieval, duplicate pressure and answer quality at a token budget was calculated. The cheapest or fastest result is not eligible if a revenue value retained without the 2025/2024 GBP million headings.

## Professional interpretation

A passing result shows that the structure-aware chunk set met the declared evidence, filter, ranking or citation rules for the sampled corpus and version. a legal chunk size is not proof that semantic and tabular evidence survived. Even a passing structure-aware chunk set cannot make an incorrect or superseded source true, nor can its historical boundary recall, table-row retrieval, duplicate pressure and answer quality at a token budget guarantee future documents or client outcomes.

Implement isolates the lesson's core operation. Apply exercises structure-aware chunk set on a firm archive, while Master defends how boundary recall, table-row retrieval, duplicate pressure and answer quality at a token budget and the failure state follow from the supplied evidence. The structure-aware chunk set remains replayable research support because a legal chunk size is not proof that semantic and tabular evidence survived; it is not autonomous advice or execution authority. It must never become autonomous advice or execution authority.
