# Anomaly detection

## The decision before the algorithm

Ranking unusual transactions for human review with Isolation Forest and local-density evidence. For this lesson the observation is a transaction or record scored against a normal reference population; the output will be interpreted by
Dev when he prioritises the morning review queue. The alert rate is bounded by review capacity, so an upper-tail score is a rank rather than a calibrated defect probability.

## Mechanism

Isolation Forest repeatedly chooses a feature and split, separating each point into nodes. Isolated records need fewer splits, so shorter paths produce larger anomaly scores. Local Outlier Factor compares each point's local reachability density with that of its neighbours, so a point can be unusual inside a dense local region even if the global distribution is broad.

For an average isolation path $E(h)$ and normalisation $c(n)$, a common score is $$s=2^{-E(h)/c(n)}.$$ A Local Outlier Factor is $$\mathrm{LOF}_k(x)=\frac{\frac{1}{k}\sum_{o\in N_k(x)}\operatorname{lrd}_k(o)}{\operatorname{lrd}_k(x)}.$$ A value above one means local neighbours are denser than the point.

A path length 4 with normalising length 8 scores $2^{-4/8}=\sqrt{1/2}$, above the 0.5 score of an average-length path 8.

## A private-wealth working example

Dev needs a morning list, not a machine declaration of fraud. A large but documented capital call, a new instrument or an adviser-corrected trade needs context. The anomaly system should show the triggering fields, retain the score, and measure analyst false-positive workload.

With a queue capacity of 2, scores [0.9, 0.2, 0.8] review rows 0 and 2; changing capacity to 1 changes workload and precision-at-capacity, not the underlying scores.

## Diagnostics

Use contamination or a reviewed alert capacity as an operational threshold, then measure precision at k, recall if labels exist, and the review time. Compare with robust rules. Stability by date and explanations in original fields matter more than a threshold's in-sample hit rate.

Compare precision in the top 20 with a threshold rule on the same reviewed rows and report whether the baseline catches the same confirmed defects.

## Python pattern

For path scores use the binary-tree normalising length rather than raw path count. For LOF, compute deterministic k-nearest neighbours, reachability distance and local density in the same scaled space. Preserve zero-density cases explicitly instead of dividing silently.

```python
import numpy as np

x = np.asarray([[2.0, 1.0], [2.1, 1.0], [30.0, 40.0]], dtype=float)
finite = np.isfinite(x).all()
```

Use a stable descending sort for equal scores and return original indices; an analyst must be able to locate the record behind a rank.

## Failure modes

A rare but correct trade can share the tail with a fat-finger error. Preprocessing can put GBP, shares and timestamp codes into unrelated units. If the contamination rate is set to the expected case rate, the model is forced to alert at that rate even when the population changes.

A rare capital call can rank highly beside a duplicated booking. Without a reviewed label and explanation, neither score distinguishes legitimate rarity from error.

## Interpretation

A high anomaly rank says the record is unusual under the fitted reference population. Without labels it does not estimate the probability of error. Report alert capacity and the base rate, and never describe an unlabelled tail as fraud or loss.

The list says which twenty rows to inspect first. Review feedback updates precision and operating limits; an unreviewed top score remains an alert, not a confirmed issue.

## Quality checklist

Record contamination or queue capacity, base rate, reviewed precision, top-field explanation and the rule baseline before opening production alerts.

A short path score can rank the duplicated booking first, but review capacity still determines how many records Dev sees. If reviewed labels are [1,0,1], queues [0,1] and [1,0] have precision 0.5; the set difference matters for review workload and explanation even when the metric ties. Use the record-level fields to break ties deterministically. LOF adds a local density comparison, so a point near a broad regime cloud can be ordinary globally and unusual inside a narrow subset. Keep both rankings and a robust univariate baseline until reviewed outcomes show which operational view catches real defects.

Scores can be sorted perfectly while every reviewed top case is harmless and a real defect sits just below capacity. Precision-at-k then exposes the operational failure; increasing tree count cannot repair a reference population or label problem. Change the capacity from twenty to twenty-five and remeasure both confirmed issues and analyst minutes so the queue limit remains a business decision.

A final probe changes alert capacity by one review and reports the altered precision and reviewer minutes, not a newly invented probability of fraud.

The final queue report should connect score, rank, capacity, triggering fields and reviewed outcome for every alerted record.
