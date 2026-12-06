# Convolutional neural networks

## The decision behind the method

Dev scans hundreds of signed client forms a week and files them by hand; Mira proposes a small image classifier to route them, and a one-dimensional variant to find local patterns in price series. The firm must establish exactly how kernel width, padding and stride determine which sequence positions contribute to each output; that is the test which turns local receptive fields into a reproducible calculation. A missing or misscaled quantity in local receptive fields can invalidate output length, channel axis and accidentally future-padded windows, changing the sign, boundary or usable meaning of the result.

## Mechanism

A convolution slides a small kernel over an input and reuses the same weights at every position. That weight sharing encodes a local-pattern prior: the same shape can be recognised regardless of where it occurs. Pooling reduces resolution and adds some translation tolerance at the cost of exact location; a one-dimensional convolution applies the same mechanism to a sequence.

The governing relationship can be written as

$$
y_t=\sum_{k=0}^{K-1}w_kx_{t+k}+b,\qquad n_{out}=\left\lfloor\frac{n+2p-(d(K-1)+1)}s\right\rfloor+1
$$

In the worked interface, kernel width, padding and stride determine which sequence positions contribute to each output. The first checks therefore target output length, channel axis and accidentally future-padded windows; failure is reported before a later average, optimiser step or allocation can disguise it.

## A small worked case

A kernel [1, -1] reports the signed one-step change of a return window. Reusing it means a price-move shape can be found in day 3 or day 20, unlike a dense layer with separate weights at each position. A hand check gives a precise invariant: for length 20, kernel 5, stride 2 and no padding, the valid path emits eight outputs. The expected intermediate comes from the invariant “for length 20, kernel 5, stride 2 and no padding, the valid path emits eight outputs”. Preserve its sign, shape and scale so a refactor cannot disguise a change in the local receptive fields mechanism.

## From mechanism to a firm workflow

In Implement, you expose the smallest calculation for local receptive fields: kernel width, padding and stride determine which sequence positions contribute to each output. Apply changes the concrete values for local receptive fields; the learner must recompute each returned field from the governing quantities, rather than retrieve the worked numbers by position. Master changes the data entering local receptive fields and withholds a second ordinary case plus a failure such as output length, channel axis and accidentally future-padded windows.

The private-wealth handoff uses the same concrete invariant: for length 20, kernel 5, stride 2 and no padding, the valid path emits eight outputs. A reviewer can reconstruct the local receptive fields intermediate from the case where for length 20, kernel 5, stride 2 and no padding, the valid path emits eight outputs, then ask which control isolates the mechanism from its input scale. The function returns named fields rather than a flourish, because output length, channel axis and accidentally future-padded windows must remain visible when the case changes.

## Diagnostics

Compare receptive field with the horizon, inspect filter outputs on synthetic patterns, verify the channel axis and use chronological split validation. For scanned forms, keep client identifiers and document-specific templates out of the test process. The decisive diagnostic is output length, channel axis and accidentally future-padded windows. For local receptive fields, place output length, channel axis and accidentally future-padded windows beside the worked intermediate; that pairing reveals whether the defect is in the data, the local mechanism or the comparison boundary.

## Failure modes and honest limits

Weight sharing is inductive bias, not financial causality. A kernel can learn market-wide shocks, document layout or a surviving company cohort, and an apparent pattern may disappear as soon as the ordering or universe changes.

For local receptive fields, the main honest limit is this: weight sharing encodes a local-pattern prior rather than a stable financial cause. For local receptive fields, a correct value cannot resolve the substantive limit that weight sharing encodes a local-pattern prior rather than a stable financial cause; it can only narrow the next calculation or research decision. The relevant stop condition is a failure of output length, channel axis and accidentally future-padded windows, or a future procedure that no longer matches the information boundary taught here. If that diagnostic fails, record which local receptive fields values were affected, then stop, simplify or retire the procedure instead of averaging the failure away. The small implementation remains useful because every named field traces the governing local receptive fields mechanism; it is not a substitute for production or economic validation. Before accepting local receptive fields, trace a normal case, the boundary implied by output length, channel axis and accidentally future-padded windows, and one invalid input through the local calculation; a final portfolio statistic would miss those defects.
