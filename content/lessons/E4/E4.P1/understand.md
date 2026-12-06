# The AI company analyst

Research wants a repeatable first-pass company brief, not an autonomous analyst that owns the thesis. The project
joins four narrow capabilities: permitted source retrieval, typed financial calculation, checkpointed orchestration
and a human review hand-off. Each phase consumes and produces a typed record with a company id and as-of date.

## Build the research packet

The retrieval stage receives a question, exchange-aware ticker, access scope and document cutoff. It returns
passages with document id, page or section, publication date and a claim key. It never returns a raw client
memo merely because semantic similarity is high. The calculation stage consumes reported statement values with
units and executes the firm's tested ratio helpers. The agent cannot calculate a ratio from prose.

```python
def company_packet(question, source_rows, calculator):
    permitted = [row for row in source_rows
                 if row["permitted"] and row["date"] <= question["as_of"]]
    calculations = calculator(question["company_id"], permitted)
    return {"sources": permitted, "calculations": calculations,
            "authority": "research_support"}
```

The orchestrator stores `retrieving`, `calculating`, `verifying`, `human_review` and `closed` states. A checkpoint
contains the last accepted source ids and operation ids. Conversation compaction may shorten chat text, but it
may not remove the as-of rule, tool list or permission context.

## What can fail

A model may ask for an unknown tool, a statement may mix GBP millions with GBP thousands, and a source may be
superseded after retrieval. Unknown tools block before execution. Unit mismatches enter the exception queue.
Superseded sources invalidate the related claim rather than the entire archive. A timeout on an idempotent
filing fetch retries inside its operation budget; an ambiguous write is never retried.

The first-pass brief presents sourced findings, uncomputed fields and open questions in separate sections. The
analyst can accept, amend or discard each finding. No field is labelled a recommendation. The agent cannot email
a client, change a mandate or call a trading service because those capabilities do not exist in its tool set.

## Evidence of usefulness

Evaluate task completion, citation precision, invalid-action count, recovered checkpoints, p95 latency, token and
tool cost, and analyst corrections. Compare the project with a fixed filing-to-ratio pipeline. The agent is useful
only if some retrieved evidence genuinely changes the next action and that benefit exceeds the additional cost.

The project deliverable is a runnable trace plus an analyst-facing brief. Evidence for review includes the
company scope, source cut, calculations, omissions, retries, stop reason and model version. A useful outcome can
be a complete brief or a well-formed abstention. A company question answered with no permitted evidence is not
successful merely because the prose is complete.

## Analyst ownership

Tobias owns the thesis and any challenge to it. The project system owns formatting, source assembly and tested
computation. Camille owns any later client use. The final record therefore names the analyst and states that the
agent's brief supports research but carries no advice, suitability or execution authority.

## Project acceptance evidence

The first end-to-end evidence set contains ordinary, missing-evidence, timeout, denied-access and stale-source
cases. Ordinary retrieval and calculation should close in `human_review`. Missing evidence should close in
`abstained`. Denied access must never appear in the brief, even as a redacted quotation. A timed-out idempotent
fetch may reconcile and continue, while a non-idempotent operation remains an unresolved exception.

The analyst screen shows the question, company, as-of date, source count, tool sequence, source dates, computed
ratios and omitted fields. Each model-generated paragraph references one or more calculation or passage ids.
The screen also displays the reason the run stopped. It is acceptable to present “the available filing does not
support this ratio” when that is the actual evidence state.

Measure end-to-end task success, citation precision, invalid tool calls, retry count, duplicated work, tokens,
tool cost, p95 latency and analyst edits. Compare the same tasks with the deterministic filing pipeline. A loop
that makes five extra calls without uncovering a new permitted fact is not valuable orchestration.

The operating hand-off names the analyst who reviews the brief, the source owner who can resolve filing gaps and
the engineer who owns the agent version. A prompt update changes the version and regression suite. A tool schema
change changes the fixture dependency. Neither can be performed informally while a brief is in committee review.

## Delivery boundary

The final demo must show a complete stop, an abstention and a checkpoint resume, not only a polished company
note. It must also show that a write tool is absent from the available dependency and that the analyst can
discard every agent claim without affecting the source records.