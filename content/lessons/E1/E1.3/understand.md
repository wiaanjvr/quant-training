# Natural language processing and tokenisation

## The firm problem

A revenue figure, `1,204,881`, was broken into several fragments before an annual-report task reached the model. The arithmetic failed before generation began. Mira needs the firm to see how tokenisation changes text and cost.

In this lesson, the token-budget inspector is a research instrument: its purpose is to expose which punctuation and numeric pieces consume budget. It can transform a filing string containing tickers, commas, decimals and units, but toy fragmentation explains shape but cannot verify numbers or replace the target tokenizer. That boundary matters when `1,204,881` being mistaken for one reliable arithmetic atom: the output can look orderly while the underlying claim remains unproven.

## The mechanism

Natural language processing covers tasks such as classification, extraction, summarisation and generation. A tokeniser maps a string to atomic integer IDs drawn from a fixed vocabulary. Byte-pair encoding starts with small units and repeatedly merges frequent adjacent pairs until a vocabulary limit is reached. Tokens are often subwords, not words: ordinary English phrases may cost one token per word, while tickers, dates, punctuation and long identifiers can be several.

The miniature should let an analyst trace a filing string containing tickers, commas, decimals and units through the point where the text is split into visible toy fragments and counted before an output reserve is added. This is not a claim that a toy reproduces every behaviour of a frontier model. The controlled example isolates this mechanism so the player can separate input tokens, output-reserve tokens and USD per rate unit from any source or policy control outside the toy.

```python
def toy_tokens(text):
    return list(text.replace(",", "").replace("-", " - ").split())

for value in ["Vale & Harrow", "GBP 1,204,881", "BRW-24-Q4"]:
    pieces = toy_tokens(value)
    print(value, len(pieces), pieces)
```

Run the token-budget inspector and predict what one controlled change should do. The input is a filing string containing tickers, commas, decimals and units; the decisive intermediate state is the point where the text is split into visible toy fragments and counted before an output reserve is added. Change one value, then connect the observed movement to which punctuation and numeric pieces consume budget. If token-budget inspector cannot connect its input change to which punctuation and numeric pieces consume budget, it is not transparent enough to reuse.

## A firm diagnostic rather than a demo

The firm case should expose `1,204,881` being mistaken for one reliable arithmetic atom. Keep the raw input tokens, output-reserve tokens and USD per rate unit beside the transformed result so an analyst can see, for example, which input produced the unexpected outcome. For this lesson, the useful baseline is a deterministic field extraction or the target model's actual tokenizer. Compare token-budget inspector with a deterministic field extraction or the target model's actual tokenizer on identical cases; a nicer display does not matter unless which punctuation and numeric pieces consume budget improves.

The edge set should include an empty report, Unicode text, a bare currency symbol and a budget that leaves no output. These are not decorative error cases. They locate where the token-budget inspector must reject an input, keep a missing state, or hand the result to a reviewer. Add a test in which the expected record is absent rather than convenient. Add a boundary near an empty report, Unicode text, a bare currency symbol and a budget that leaves no output where a silent coercion, rounding rule or default would alter the token-budget inspector interpretation.

## Units, evidence and operating cost

Label input tokens, output-reserve tokens and USD per rate unit explicitly. This token-budget inspector is local and has no provider bill, although a future integration may add the cost of processing, storage or review around input tokens, output-reserve tokens and USD per rate unit. Record the configuration and source version beside those quantities. Re-running the same token-budget inspector should reproduce the deterministic calculation, while any remaining sampling or configuration variation must be reported rather than hidden in an average.

The internal representation used by token-budget inspector is not, by itself, investment evidence. Use token-budget inspector to inspect which punctuation and numeric pieces consume budget, then separately verify the source field and firm-specific identity, date or permission needed for the task. toy fragmentation explains shape but cannot verify numbers or replace the target tokenizer. No score or formatted state from token-budget inspector can substitute for that verification of input tokens, output-reserve tokens and USD per rate unit.

## Professional interpretation

A pass means the declared token-budget inspector handled the named inputs and failures for the tested population. State a deterministic field extraction or the target model's actual tokenizer, the edge cases and what remained uncertain. When an empty report, Unicode text, a bare currency symbol and a budget that leaves no output, token-budget inspector should reject, review or abstain rather than invent a plausible continuation. The controlled token-budget inspector history does not establish future profitability, suitability or the authority to act on which punctuation and numeric pieces consume budget.

Implement isolates the core transformation. Apply carries the token-budget inspector onto named firm records and tests whether input tokens, output-reserve tokens and USD per rate unit remain traceable at its operating boundary. Master asks you to preserve which punctuation and numeric pieces consume budget while handling an empty report, Unicode text, a bare currency symbol and a budget that leaves no output and keeping the limitation visible. A reviewer of token-budget inspector should be able to replay a filing string containing tickers, commas, decimals and units, inspect the transformation and halt the workflow without reconstructing hidden assumptions.
