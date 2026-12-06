# Attention and Transformers

## The decision behind the method

Every AI tool the firm is being sold is built on the Transformer; Mira wants the team to have implemented one block themselves before evaluating any of them. The firm must establish exactly how query-key scores are scaled, masked, normalised and then used to aggregate values; that is the test which turns attention aggregation into a reproducible calculation. A missing or misscaled quantity in attention aggregation can invalidate causal-mask leakage, non-unit row sums and attention weight changes with key width, changing the sign, boundary or usable meaning of the result.

## Mechanism

Scaled dot-product attention compares each query with every key, normalises the similarities with softmax and takes a weighted sum of values. Multi-head attention learns several subspaces, while residual connections, layer normalisation and positional information let a Transformer combine direct and globally mixed information without recurrence.

The governing relationship can be written as

$$
\operatorname{Attention}(Q,K,V)=\operatorname{softmax}\left(\frac{QK^T}{\sqrt{d_k}}+M\right)V
$$

In the worked interface, query-key scores are scaled, masked, normalised and then used to aggregate values. The first checks therefore target causal-mask leakage, non-unit row sums and attention weight changes with key width; failure is reported before a later average, optimiser step or allocation can disguise it.

## A small worked case

For 20 observations in a chronology, a causal mask gives position t no access to keys after t. Scaling by the square root of key width stops large dot products pushing softmax towards a one-hot distribution. A hand check gives a precise invariant: for equal two-dimensional scores, softmax weights sum to one after division by the square root of two. The expected intermediate comes from the invariant “for equal two-dimensional scores, softmax weights sum to one after division by the square root of two”. Preserve its sign, shape and scale so a refactor cannot disguise a change in the attention aggregation mechanism.

## From mechanism to a firm workflow

In Implement, you expose the smallest calculation for attention aggregation: query-key scores are scaled, masked, normalised and then used to aggregate values. Apply changes the concrete values for attention aggregation; the learner must recompute each returned field from the governing quantities, rather than retrieve the worked numbers by position. Master changes the data entering attention aggregation and withholds a second ordinary case plus a failure such as causal-mask leakage, non-unit row sums and attention weight changes with key width.

The private-wealth handoff uses the same concrete invariant: for equal two-dimensional scores, softmax weights sum to one after division by the square root of two. A reviewer can reconstruct the attention aggregation intermediate from the case where for equal two-dimensional scores, softmax weights sum to one after division by the square root of two, then ask which control isolates the mechanism from its input scale. The function returns named fields rather than a flourish, because causal-mask leakage, non-unit row sums and attention weight changes with key width must remain visible when the case changes.

## Diagnostics

Inspect attention as an aggregation of tensors, not an explanation. Check mask coverage, row sums, sensitivity to ordering, parameter count and performance against a temporal baseline. The decisive diagnostic is causal-mask leakage, non-unit row sums and attention weight changes with key width. For attention aggregation, place causal-mask leakage, non-unit row sums and attention weight changes with key width beside the worked intermediate; that pairing reveals whether the defect is in the data, the local mechanism or the comparison boundary.

## Failure modes and honest limits

Attention can attend to spurious future dates if the mask is wrong. It is also quadratic in sequence length, and high attention weight does not prove economic causation or produce a reliable explanation for the investment committee.

For attention aggregation, the main honest limit is this: attention weight shows where the model read, not why the target moved. For attention aggregation, a correct value cannot resolve the substantive limit that attention weight shows where the model read, not why the target moved; it can only narrow the next calculation or research decision. The relevant stop condition is a failure of causal-mask leakage, non-unit row sums and attention weight changes with key width, or a future procedure that no longer matches the information boundary taught here. If that diagnostic fails, record which attention aggregation values were affected, then stop, simplify or retire the procedure instead of averaging the failure away. The small implementation remains useful because every named field traces the governing attention aggregation mechanism; it is not a substitute for production or economic validation. Before accepting attention aggregation, trace a normal case, the boundary implied by causal-mask leakage, non-unit row sums and attention weight changes with key width, and one invalid input through the local calculation; a final portfolio statistic would miss those defects.
