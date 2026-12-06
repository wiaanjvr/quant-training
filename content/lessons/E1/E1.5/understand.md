# Attention and Transformers

## The firm problem

Two instances of 'its' in a regulatory sentence refer to different organisations. Mira wants to demonstrate how a model can use relationships inside the sequence without pretending an attention heat map is an explanation of a financial conclusion.

In this lesson, the attention audit is a research instrument: its purpose is to expose how a logit change redistributes weight and changes the output vector. It can transform query, key and value vectors for one small token sequence, but normalised attention weights are internal coefficients, not causal explanations or provenance. That boundary matters when an attention heat map being presented as a financial citation: the output can look orderly while the underlying claim remains unproven.

## The mechanism

Scaled dot-product attention treats each token as a query, key and value. Query-key dot products measure compatibility, division by the square root of the key width keeps the scale manageable, softmax turns scores into positive weights summing to one, and the weights combine value vectors. A Transformer uses multi-head attention in parallel, feed-forward blocks, residual connections and layer normalisation. Positional information adds or encodes order because attention alone is permutation symmetric.

The miniature should let an analyst trace query, key and value vectors for one small token sequence through the point where scaled query-key products become normalised weights that combine value vectors. This is not a claim that a toy reproduces every behaviour of a frontier model. The controlled example isolates this mechanism so the player can separate dimensionless logits, probabilities and vector coordinates from any source or policy control outside the toy.

```python
from math import exp, sqrt
query = [1.0, 0.0]
keys = [[1.0, 0.0], [0.0, 1.0]]
values = [[2.0], [6.0]]
scores = [sum(a*b for a,b in zip(query,k))/sqrt(len(k)) for k in keys]
weights = [exp(x-max(scores))/sum(exp(y-max(scores)) for y in scores)
           for x in scores]
weighted_value = sum(w*v[0] for w,v in zip(weights, values))
print(round(weighted_value, 3), [round(w,3) for w in weights])
```

Run the attention audit and predict what one controlled change should do. The input is query, key and value vectors for one small token sequence; the decisive intermediate state is the point where scaled query-key products become normalised weights that combine value vectors. Change one value, then connect the observed movement to how a logit change redistributes weight and changes the output vector. If attention audit cannot connect its input change to how a logit change redistributes weight and changes the output vector, it is not transparent enough to reuse.

## A firm diagnostic rather than a demo

The firm case should expose an attention heat map being presented as a financial citation. Keep the raw dimensionless logits, probabilities and vector coordinates beside the transformed result so an analyst can see, for example, which input produced the unexpected outcome. For this lesson, the useful baseline is a stated uniform-weight lookup or a simple exact rule for the toy relation. Compare attention audit with a stated uniform-weight lookup or a simple exact rule for the toy relation on identical cases; a nicer display does not matter unless how a logit change redistributes weight and changes the output vector improves.

The edge set should include unequal dimensions, non-finite logits and all-equal keys. These are not decorative error cases. They locate where the attention audit must reject an input, keep a missing state, or hand the result to a reviewer. Add a test in which the expected record is absent rather than convenient. Add a boundary near unequal dimensions, non-finite logits and all-equal keys where a silent coercion, rounding rule or default would alter the attention audit interpretation.

## Units, evidence and operating cost

Label dimensionless logits, probabilities and vector coordinates explicitly. This attention audit is local and has no provider bill, although a future integration may add the cost of processing, storage or review around dimensionless logits, probabilities and vector coordinates. Record the configuration and source version beside those quantities. Re-running the same attention audit should reproduce the deterministic calculation, while any remaining sampling or configuration variation must be reported rather than hidden in an average.

The internal representation used by attention audit is not, by itself, investment evidence. Use attention audit to inspect how a logit change redistributes weight and changes the output vector, then separately verify the source field and firm-specific identity, date or permission needed for the task. normalised attention weights are internal coefficients, not causal explanations or provenance. No score or formatted state from attention audit can substitute for that verification of dimensionless logits, probabilities and vector coordinates.

## Professional interpretation

A pass means the declared attention audit handled the named inputs and failures for the tested population. State a stated uniform-weight lookup or a simple exact rule for the toy relation, the edge cases and what remained uncertain. When unequal dimensions, non-finite logits and all-equal keys, attention audit should reject, review or abstain rather than invent a plausible continuation. The controlled attention audit history does not establish future profitability, suitability or the authority to act on how a logit change redistributes weight and changes the output vector.

Implement isolates the core transformation. Apply carries the attention audit onto named firm records and tests whether dimensionless logits, probabilities and vector coordinates remain traceable at its operating boundary. Master asks you to preserve how a logit change redistributes weight and changes the output vector while handling unequal dimensions, non-finite logits and all-equal keys and keeping the limitation visible. A reviewer of attention audit should be able to replay query, key and value vectors for one small token sequence, inspect the transformation and halt the workflow without reconstructing hidden assumptions.
