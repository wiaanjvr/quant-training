# Document ingestion

## The research-archive problem

Forty thousand archive files have inconsistent names, six formats and scrambled tables. A useful RAG system begins with an ingestion record, not by sending raw bytes into an embedding model.

This lesson builds a idempotent ingestion manifest, where the model sees only the evidence the retrieval layer is willing to place behind a named source ID. The idempotent ingestion manifest starts from source ID, raw content, date, access class and parser version; after content hashes and parser metadata identify unchanged, changed and duplicate source versions, the system must still distinguish a supported claim from missing evidence. That separation exposes rerunning one PDF adds another set of identical chunks and lets the firm stop at the responsible boundary instead of rewriting the answer prompt blindly.

## The mechanism

Ingestion discovers a file, computes a stable content fingerprint, parses text and tables, attaches metadata, normalises identifiers and emits immutable source versions for indexing. PDF layout, scanned pages and transcripts need different parsers. Idempotent ingestion means rerunning the same source version does not duplicate chunks; a changed source creates a new version and allows old index entries to be removed.

The mechanism can be inspected with a deterministic miniature. The sandbox exercises the idempotent ingestion manifest without a network, so duplicate rate, parse failures, metadata completeness and re-index drift can be inspected independently of a provider's prose.

```python
from hashlib import sha256

def ingest_record(path, raw, source_date, access_level):
    if not path or not raw or not source_date:
        raise ValueError("path, content and date are required")
    return {"path": path, "version": sha256(raw.encode()).hexdigest(),
            "source_date": source_date, "access_level": access_level}

print(ingest_record("committee/BRW.txt", "Margin pressure.", "2024-03-12", "research")["version"][:8])
```

Run the idempotent ingestion manifest and predict the trace before reading the output. The request starts with source ID, raw content, date, access class and parser version. Follow the exact point where content hashes and parser metadata identify unchanged, changed and duplicate source versions, then identify the selected IDs, scores, metrics or state that another analyst can use to diagnose the run.

## Follow the evidence through the pipeline

For idempotent ingestion manifest, the decisive trust transition is the point where content hashes and parser metadata identify unchanged, changed and duplicate source versions. Preserve the source, version and permission attributes required by the idempotent ingestion manifest. A similar-looking record is not eligible for idempotent ingestion manifest unless the date, access and task fields survive the operation that produces duplicate rate, parse failures, metadata completeness and re-index drift. Keep those constraints beside the trace for idempotent ingestion manifest; a later prompt cannot recreate lost eligibility or source metadata.

The useful experiment is empty OCR, a filename-only record, duplicate bytes and a changed source with the same ID. In particular, verify rerunning one PDF adds another set of identical chunks. A releasable idempotent ingestion manifest returns the IDs, duplicate rate, parse failures, metadata completeness and re-index drift value or abstention state needed to diagnose rerunning one PDF adds another set of identical chunks. Rewording the answer cannot repair the specific idempotent ingestion manifest failure shown by empty OCR, a filename-only record, duplicate bytes and a changed source with the same ID or rerunning one PDF adds another set of identical chunks.

## Diagnose failures by layer

Use the following separation for investigation:

- source failure: required metadata, table structure or content version was not preserved;
- retrieval failure: an eligible relevant item was absent or a disallowed item entered the candidate universe;
- ranking or metric failure: the expected order or duplicate rate, parse failures, metadata completeness and re-index drift disagrees with the reviewed labels;
- use failure: an assembled passage, citation or generated claim is interpreted outside its evidence.

These states point to different fixes. Re-indexing is not the answer to an unsupported citation, and stronger wording is not the answer to rerunning one PDF adds another set of identical chunks. Build a controlled case around empty OCR, a filename-only record, duplicate bytes and a changed source with the same ID for each layer that this lesson can affect.

## Evaluation, cost and governance

Construct ingestion canaries before changing parsers, hashes or re-indexing rules. For this lesson, each row should record source ID, raw content, date, access class and parser version and the expected duplicate rate, parse failures, metadata completeness and re-index drift. Report duplicate rate, parse failures, metadata completeness and re-index drift by the query or slice that exercises empty OCR, a filename-only record, duplicate bytes and a changed source with the same ID; a familiar company average can conceal the lesson's actual failure.

Track parsing time, temporary storage and the number of chunks written or deleted. Expanding the idempotent ingestion manifest may improve coverage while increasing parsing time, temporary storage and the number of chunks written or deleted, so the gain must be shown by the measured outcome. Any cached or indexed idempotent ingestion manifest state must preserve the source, version and entitlement assumptions under which duplicate rate, parse failures, metadata completeness and re-index drift was calculated. The cheapest or fastest result is not eligible if rerunning one PDF adds another set of identical chunks.

## Professional interpretation

A passing result shows that the idempotent ingestion manifest met the declared evidence, filter, ranking or citation rules for the sampled corpus and version. a stable hash proves byte identity, not that OCR or table extraction is correct. Even a passing idempotent ingestion manifest cannot make an incorrect or superseded source true, nor can its historical duplicate rate, parse failures, metadata completeness and re-index drift guarantee future documents or client outcomes.

Implement isolates the lesson's core operation. Apply exercises idempotent ingestion manifest on a firm archive, while Master defends how duplicate rate, parse failures, metadata completeness and re-index drift and the failure state follow from the supplied evidence. The idempotent ingestion manifest remains replayable research support because a stable hash proves byte identity, not that OCR or table extraction is correct; it is not autonomous advice or execution authority. It must never become autonomous advice or execution authority.
