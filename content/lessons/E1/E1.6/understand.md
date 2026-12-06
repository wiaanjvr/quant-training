# Large language models and inference

## The firm problem

A draft summary states a profit figure absent from every filing. Tobias needs to understand why fluent next-token prediction can invent a plausible number and where controls enter the generation process.

In this lesson, the inference-control card is a research instrument: its purpose is to expose how temperature changes dispersion without adding evidence. It can transform token logits, temperature, top-p and a source-availability flag, but a seed and stable sampling path improve repeatability, never factual accuracy. That boundary matters when a repeatable fluent figure selected from no verified source: the output can look orderly while the underlying claim remains unproven.

## The mechanism

A large language model is pretrained on a next-token objective: given prior tokens, predict a probability distribution over the next token. Inference repeatedly computes that distribution, selects a token, appends it and repeats. Temperature rescales logits; low values sharpen the distribution and high values flatten it. Top-p sampling keeps the smallest prefix whose cumulative probability reaches p, while greedy decoding chooses the largest probability at each step.

The miniature should let an analyst trace token logits, temperature, top-p and a source-availability flag through the point where logits become a distribution, an allowed top-p prefix and a greedy choice. This is not a claim that a toy reproduces every behaviour of a frontier model. The controlled example isolates this mechanism so the player can separate probability, top-p cumulative mass and token ID from any source or policy control outside the toy.

```python
from math import exp
logits = [2.0, 1.0, 0.0]
temperature = 0.7
scaled = [x / temperature for x in logits]
peak = max(scaled)
weights = [exp(x-peak) for x in scaled]
probs = [x/sum(weights) for x in weights]
print([round(x,3) for x in probs], max(range(3), key=probs.__getitem__))
```

Run the inference-control card and predict what one controlled change should do. The input is token logits, temperature, top-p and a source-availability flag; the decisive intermediate state is the point where logits become a distribution, an allowed top-p prefix and a greedy choice. Change one value, then connect the observed movement to how temperature changes dispersion without adding evidence. If inference-control card cannot connect its input change to how temperature changes dispersion without adding evidence, it is not transparent enough to reuse.

## A firm diagnostic rather than a demo

The firm case should expose a repeatable fluent figure selected from no verified source. Keep the raw probability, top-p cumulative mass and token ID beside the transformed result so an analyst can see, for example, which input produced the unexpected outcome. For this lesson, the useful baseline is the same prompt at a fixed decoding setting or a cited extraction rule. Compare inference-control card with the same prompt at a fixed decoding setting or a cited extraction rule on identical cases; a nicer display does not matter unless how temperature changes dispersion without adding evidence improves.

The edge set should include zero temperature, top-p outside the interval and ties in the greedy choice. These are not decorative error cases. They locate where the inference-control card must reject an input, keep a missing state, or hand the result to a reviewer. Add a test in which the expected record is absent rather than convenient. Add a boundary near zero temperature, top-p outside the interval and ties in the greedy choice where a silent coercion, rounding rule or default would alter the inference-control card interpretation.

## Units, evidence and operating cost

Label probability, top-p cumulative mass and token ID explicitly. This inference-control card is local and has no provider bill, although a future integration may add the cost of processing, storage or review around probability, top-p cumulative mass and token ID. Record the configuration and source version beside those quantities. Re-running the same inference-control card should reproduce the deterministic calculation, while any remaining sampling or configuration variation must be reported rather than hidden in an average.

The internal representation used by inference-control card is not, by itself, investment evidence. Use inference-control card to inspect how temperature changes dispersion without adding evidence, then separately verify the source field and firm-specific identity, date or permission needed for the task. a seed and stable sampling path improve repeatability, never factual accuracy. No score or formatted state from inference-control card can substitute for that verification of probability, top-p cumulative mass and token ID.

## Professional interpretation

A pass means the declared inference-control card handled the named inputs and failures for the tested population. State the same prompt at a fixed decoding setting or a cited extraction rule, the edge cases and what remained uncertain. When zero temperature, top-p outside the interval and ties in the greedy choice, inference-control card should reject, review or abstain rather than invent a plausible continuation. The controlled inference-control card history does not establish future profitability, suitability or the authority to act on how temperature changes dispersion without adding evidence.

Implement isolates the core transformation. Apply carries the inference-control card onto named firm records and tests whether probability, top-p cumulative mass and token ID remain traceable at its operating boundary. Master asks you to preserve how temperature changes dispersion without adding evidence while handling zero temperature, top-p outside the interval and ties in the greedy choice and keeping the limitation visible. A reviewer of inference-control card should be able to replay token logits, temperature, top-p and a source-availability flag, inspect the transformation and halt the workflow without reconstructing hidden assumptions.
