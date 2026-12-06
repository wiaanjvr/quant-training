# Context windows

## The firm problem

A 300-page annual report is pasted into a chat. The response discusses the beginning and ignores the risk note near the end. The model has an input limit, and a conversation service does not automatically retain a durable memory.

In this lesson, the context-window plan is a research instrument: its purpose is to expose which chunks fit, which mandatory item is missing and how much headroom remains. It can transform chunk IDs, token counts, relevance and required source IDs, but fitting the window neither creates memory nor proves that every position will be used equally. That boundary matters when an accounts note silently dropped while a generic introduction is retained: the output can look orderly while the underlying claim remains unproven.

## The mechanism

A context window is the token capacity available to the model's input plus generated output, subject to the model adapter's rules. Tokens outside that budget must be truncated or not supplied. A model call is generally stateless: only information in the current request and any separately supplied state can influence it. Position effects mean that merely fitting a long sequence does not ensure every passage is used equally.

The miniature should let an analyst trace chunk IDs, token counts, relevance and required source IDs through the point where required evidence is prioritised inside an input capacity after the output reserve. This is not a claim that a toy reproduces every behaviour of a frontier model. The controlled example isolates this mechanism so the player can separate input tokens, output-reserve tokens and headroom from any source or policy control outside the toy.

```python
def fit_context(chunks, token_limit):
    used = []
    total = 0
    for chunk in chunks:
        if total + len(chunk) <= token_limit:
            used.append(chunk)
            total += len(chunk)
        else:
            break
    return used, total

print(fit_context([[1]*80, [1]*80, [1]*40], 175)[1])
```

Run the context-window plan and predict what one controlled change should do. The input is chunk IDs, token counts, relevance and required source IDs; the decisive intermediate state is the point where required evidence is prioritised inside an input capacity after the output reserve. Change one value, then connect the observed movement to which chunks fit, which mandatory item is missing and how much headroom remains. If context-window plan cannot connect its input change to which chunks fit, which mandatory item is missing and how much headroom remains, it is not transparent enough to reuse.

## A firm diagnostic rather than a demo

The firm case should expose an accounts note silently dropped while a generic introduction is retained. Keep the raw input tokens, output-reserve tokens and headroom beside the transformed result so an analyst can see, for example, which input produced the unexpected outcome. For this lesson, the useful baseline is relevance-ranked retrieval or the analyst's mandatory-evidence list. Compare context-window plan with relevance-ranked retrieval or the analyst's mandatory-evidence list on identical cases; a nicer display does not matter unless which chunks fit, which mandatory item is missing and how much headroom remains improves.

The edge set should include a chunk larger than capacity, a zero reserve, duplicate IDs and a required item that cannot fit. These are not decorative error cases. They locate where the context-window plan must reject an input, keep a missing state, or hand the result to a reviewer. Add a test in which the expected record is absent rather than convenient. Add a boundary near a chunk larger than capacity, a zero reserve, duplicate IDs and a required item that cannot fit where a silent coercion, rounding rule or default would alter the context-window plan interpretation.

## Units, evidence and operating cost

Label input tokens, output-reserve tokens and headroom explicitly. This context-window plan is local and has no provider bill, although a future integration may add the cost of processing, storage or review around input tokens, output-reserve tokens and headroom. Record the configuration and source version beside those quantities. Re-running the same context-window plan should reproduce the deterministic calculation, while any remaining sampling or configuration variation must be reported rather than hidden in an average.

The internal representation used by context-window plan is not, by itself, investment evidence. Use context-window plan to inspect which chunks fit, which mandatory item is missing and how much headroom remains, then separately verify the source field and firm-specific identity, date or permission needed for the task. fitting the window neither creates memory nor proves that every position will be used equally. No score or formatted state from context-window plan can substitute for that verification of input tokens, output-reserve tokens and headroom.

## Professional interpretation

A pass means the declared context-window plan handled the named inputs and failures for the tested population. State relevance-ranked retrieval or the analyst's mandatory-evidence list, the edge cases and what remained uncertain. When a chunk larger than capacity, a zero reserve, duplicate IDs and a required item that cannot fit, context-window plan should reject, review or abstain rather than invent a plausible continuation. The controlled context-window plan history does not establish future profitability, suitability or the authority to act on which chunks fit, which mandatory item is missing and how much headroom remains.

Implement isolates the core transformation. Apply carries the context-window plan onto named firm records and tests whether input tokens, output-reserve tokens and headroom remain traceable at its operating boundary. Master asks you to preserve which chunks fit, which mandatory item is missing and how much headroom remains while handling a chunk larger than capacity, a zero reserve, duplicate IDs and a required item that cannot fit and keeping the limitation visible. A reviewer of context-window plan should be able to replay chunk IDs, token counts, relevance and required source IDs, inspect the transformation and halt the workflow without reconstructing hidden assumptions.
