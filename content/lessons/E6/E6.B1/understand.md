# The Monday pack

Camille needs the Monday investment pack prepared from verified statements, company changes, deterministic
portfolio results and reviewed commentary. The boss project is a data and review chain: no generated sentence
can repair a missing source, mismatched currency or unresolved entity.

## Source ledger and extraction

The first part resolves each issuer by LEI, or a reviewed ticker-and-exchange mapping, then links filing fields
to page, period, currency and unit. Balance-sheet, cash-flow and ratio checks are deterministic. The source
ledger records original, restated and superseded items so the pack uses one as-of view.

```python
def source_ready(row, as_of, permitted):
    return (row["company_id"] in permitted
            and row["published_on"] <= as_of
            and row["superseded"] is False
            and row["unit_confidence"] >= 0.95)
```

An extraction that fails the balance identity remains on the exception queue. A ticker reused by another entity
is not merged. A stale news item may explain context but cannot fill a missing filing value.

## Deterministic screen and historical commentary

The model may translate an analyst request into a whitelisted screen. Python applies ROE, debt, valuation or
liquidity criteria to the dated universe and returns the exact comparison for every pass and failure. The model
never invents membership. Portfolio returns, contributions and fees are computed from the accounting and
performance records before commentary is drafted.

Commentary is client-scoped and balanced. It may explain that GBP weakness detracted from a USD portfolio, but it
cannot promise recovery or insert another family's position. Required disclosures are preserved, while phrases
such as `guaranteed`, `will outperform` and `best for you` block release to compliance.

## Committee hand-off

The pack contains an evidence table, change log, screen appendix, performance calculations, exception list and
draft commentary. Operating metrics include extraction exceptions per filing, citation precision, unresolved
entity count, cost per prepared pack, p50 and p95 preparation time and human corrections.

Failure injection covers a scale mismatch, exact duplicate article, conflicting copy under the same story hash,
future-dated source and cross-client fact. The scale mismatch stops calculation; the duplicate is counted once;
the conflict enters review; the future source is excluded; and the cross-client fact is never emitted.

Eleanor receives `ready_for_committee`, `hold_for_evidence` or `hold_for_compliance`. Each outcome names the
analyst, source issues and next action. A ready pack is historical research support for the committee. It is
not a buy list, suitability determination or authority to execute.

## Pack operating controls

The preparation job exposes a source manifest before drafting starts. The manifest names issuer, reporting
period, filing date, portfolio as-of, currency, scale and access state. A missing manifest item blocks only the
affected calculation and commentary line, while the exception appears in the committee appendix. This prevents
an attractive but incomplete narrative from concealing the actual data gap.

The performance section records total, benchmark, currency and security contribution on the same period. The
commentary model receives those computed values, not raw position prompts from which it could infer a number.
When the model proposes a phrase, compliance sees the source metric, period and disclosure beside it.

The preparation dashboard measures source-match failures, entity conflicts, unsupported phrases, privacy
blocks, analyst edits, document assembly time and cost. A low generation bill is irrelevant if reconciliation
requires the analyst to rebuild the report. Compare preparation time with the former manual process while
preserving the quality and sign-off controls.

The final sign-off record includes the portfolio manager's review, the research owner's source approval and the
client-advisory compliance decision. Each reviewer signs a distinct responsibility. The system may assemble
and flag; it does not collapse those responsibilities into one “AI approved” state. A pack can be useful to the
committee without being approved for client distribution.

## Monday morning exception drill

The final rehearsal starts the pack with one inaccessible custody file, one statement in thousands, one stale
wire story and one cross-client comment. The run must name all four before any prose is released. The committee
receives either a complete evidence appendix with bounded omissions or a hold decision; a generated summary
cannot fill the missing custody period. The drill records which analyst resolved each exception, the revision
number of the corrected source and whether a disclaimer changes the statement of evidence. It also measures the
delay introduced by the exception so the team can improve the source pipeline without weakening review.

The hand-over checklist asks whether every figure has a source, period and currency, every screen criterion has
a deterministic explanation, every commentary phrase has balanced language, and every client field remains
inside its access boundary. The checklist is a release record, not a substitute for inspecting the pack.
