# The archive answers back

## The integrated boss task

The boss is a final release gate for the archive RAG system. Part 1 ingests dated and permissioned records into bounded chunks. Part 2 retrieves exact company evidence inside hard access and as-of filters. Part 3 checks Recall@k, MRR, citations and release state. A fluent summary is deliberately absent: the assessment asks for the evidence controls that would make one safe.

Parsing starts with source identity. A chunk needs an ID, text span, date and access level, and the parser must reject incomplete metadata. A size limit can split prose, but a financial table must keep headings, units and periods together. Overlap may bridge a sentence boundary, but duplicates must not crowd out independent evidence. The content is indexed only after a deterministic record has been produced.

Temporal retrieval is a query constraint, not a post-hoc explanation. A 2017 thesis cannot answer a current-view question when a 2021 withdrawal exists unless the user explicitly asks for the 2017 record. Similarly, an analyst's exact question must retain company, period, metric and entitlement through rewriting or decomposition. Every hop repeats the constraints and has a bounded count.

Permission must precede ranking. An inaccessible client note is not a low-score candidate. It is absent from the allowed universe. The search then combines exact lexical evidence for tickers and names with semantic candidates for paraphrases. Reranking can reorder this candidate pool but cannot recover a passage omitted by the initial searches or by a filter.

## Metrics and release gate

The boss uses more than one metric. Recall@k shows whether reviewed relevant IDs were retrieved. MRR shows how soon the first relevant result appears. Graded nDCG, where available, tests ordering. These retrieval values do not prove that generated claims are supported. The release gate therefore checks that citation IDs exist in retrieved context, while a production golden set also checks the cited passage semantically and checks correct abstention.

The golden set must be independent of the tuning set. It includes exact tickers, covenant negation, tables, current and superseded periods, confidential canaries and multi-hop comparisons. Its rows hold expected facts and slices, not an answer string copied from the demo. A small sample needs an uncertainty statement. One dangerous permission failure is a release blocker regardless of an attractive aggregate mean.

Record latency and cost for query, retrieval, reranking and final generation separately. More context can raise recall and cost at the same time. A release decision chooses a point that meets quality, safety and operating budgets, and records every version. A cached response is used only when model, prompt, source, entitlement and as-of dimensions match.

## Final interpretation

The release result can show an answer, abstain, or return a diagnosed failure. If citation validity is false or required retrieval evidence is missing, abstention is the correct state. A passing case means the tested archive questions were handled within the stated boundary. It does not certify every future document or make the source itself true. The system remains a research tool under human interpretation and never autonomous investment advice or execution authority.

## Releasing or stopping

During a boss review, trace the four deliberately different outcomes: an answer with a supported citation, a retrieval miss, an ineligible confidential hit and a stale but semantically relevant note. Only the first should become an answer when the material evidence is complete. The others must be visible as abstention, filter enforcement or temporal failure. This is stronger than an aggregate score because it proves the risky branches cannot silently become prose.

The final report should list corpus hash, parser and chunker version, embedding and search configuration, access policy version, golden-set version, sample count, metric means, material slice failures, p95 latency and token cost. Re-run the same query trace after each dependency change. A reviewer who cannot reproduce the path from source to citation should treat the system as unreleasable.

The system may make analysts faster at finding and comparing evidence. It must not add a fact, select the client's action or hide that no current note exists. A release gate protects those limits even when the language is polished, the relevant passage appears near the top and a demo audience expects a confident answer. In research support, a precise stop can be the most valuable result.
