# The research RAG system

## The integrated project

The project turns the firm's archive into a replayable retrieval service. Part 1 ingests source records and produces stable chunk identities. Part 2 searches only the permitted candidate universe and exposes scores and IDs. Part 3 constructs a cited answer state or abstains, then returns retrieval evidence and the system limit. Each part is a testable boundary rather than a hidden prompt chain.

Source preparation starts with identity and provenance. A document needs a stable ID, source or publication date, access level and content. Hashing detects unchanged reruns and changed content versions. A chunk repeats the attributes needed for filtering and carries a section or chunk anchor that a citation can name. Tables retain headers, periods and units. A parser failure is quarantined rather than indexed as credible prose.

Search is not a bare nearest-neighbour call. The request supplies an exact company or metric and the trusted entitlement for the user. Lexical candidates protect symbols and precise clauses; vector candidates can add paraphrases. Rank fusion and reranking operate only inside eligible content. Access filtering must happen before top-k and expensive reranking so a confidential item cannot consume the safe result budget.

The context budget is finite. Exact-text duplicates are removed, source diversity is retained and the output token reserve remains available. A citation is valid only when its ID belongs to the assembled context. The passage must also support the material claim. A valid syntax string by itself is not evidence. If the relevant chunk is absent, inaccessible or from the wrong period, the correct answer state is abstention.

Evaluation joins retrieval and generation. The golden set pairs realistic questions with reviewed relevant IDs, graded relevance and expected answer facts. Report Recall@k, MRR and nDCG at a declared k; also report unsupported claims, correct abstention, citation validity, latency and token cost. Slice by exact ticker, negation, table, multi-hop, temporal and access cases. A demo question is not a sample.

## Operating controls

Every request trace records query, as-of date, entitlement, index and embedding versions, candidate IDs, assembled IDs, answer state and latency. A deleted or updated source must leave the raw store, vector index and response cache together. Cache keys include the source, prompt and audience dimensions. Access canaries verify that known confidential records never appear for an unauthorised role.

Cost and speed trade against quality. More candidates can recover a missed source but increase reranking latency; more assembled context consumes output budget and can bury evidence. Select chunk size, ANN parameters and candidate pool from golden-set evidence, not intuition. Use exact search as a recall reference on a controlled subset. Changes to embedding, parser or chunking require a new version and a new regression pass.

## Project handover

The handover is complete when the archive can be reprocessed idempotently, a user sees only permitted dated content, an answer cites actual assembled evidence, and missing evidence leads to abstention. The final record distinguishes retrieval misses from generation errors and records where money and time were spent. It is then possible to fix the responsible layer rather than replacing the prompt blindly.

This system supports research. A source may itself be wrong, outdated or superseded, and a passing metric is limited to the tested corpus and version. Nothing here authorises client advice or execution. Human review remains responsible for interpretation, investment judgement and any downstream action.

## Debugging the pipeline

A strong project report does not stop at the final answer. For one question, retain the exact tokenised query or embedding version, filtered candidate count, lexical and dense rank lists, fused order, reranked pool, assembled passages, citations and abstention reason. This trace makes it possible to distinguish an ingestion failure from a search miss and a search miss from a bad synthesis.

Test changes one variable at a time. Re-index with a smaller chunk to see whether the paragraph is found, then hold indexing fixed and change hybrid weighting, then hold retrieval fixed and test context order. Compare cost and latency beside Recall@k and claim support. A change that improves one demo while reducing access, table or temporal performance is not a promotion. The best result is the measured configuration that passes the required slices inside the operating budget.

When a source changes, rerun hash, chunk and index lineage. When a user leaves a client team, invalidate permissions and cached answers. When an answer is superseded, the archive should preserve the historical note but keep it distinct from the current view. These lifecycle cases are part of retrieval quality because stale or over-permitted evidence is operationally wrong even when it is semantically close.
