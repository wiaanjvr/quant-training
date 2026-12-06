# Hierarchical clustering

## The decision before the algorithm

Building and cutting a hierarchy of assets using correlation-aware distance. For this lesson the observation is a set of aligned return correlations between securities; the output will be interpreted by
Ingrid when she challenges sector buckets. The correlation window, holiday alignment and treatment of missing prices determine which assets may merge.

## Mechanism

Hierarchical clustering repeatedly merges the two closest current groups. Single linkage measures the nearest pair, complete linkage the farthest, and average linkage the mean of every cross-group pair. A dendrogram records the merge order and height.

For returns $r_i,r_j$ with correlation $\rho_{ij}$, a correlation distance is $$d_{ij}=\sqrt{2(1-\rho_{ij})}.$$ At a merge, single linkage is $\min d(a,b)$, complete is $\max d(a,b)$ and average is the mean over both clusters. Correlation distance is a metric assumption after the data have been aligned.

Correlation zero gives distance $\sqrt2$ and correlation negative one gives distance 2, making perfect opposition the largest pair gap.

## A private-wealth working example

Ingrid can use return-behaviour clusters to challenge official sector labels, not to replace a mandate. A gold miner and a software company can move together during a liquidity regime without sharing cash-flow drivers. Cluster membership is a monitoring lens.

If a miner and software stock correlate at 0.8, their distance is approximately 0.632 because sqrt(0.4) is 0.632; their official sectors do not alter this merge cost.

## Diagnostics

The cophenetic distance from a cut should broadly preserve pair distances, while a cut's cluster sizes and stability under a small date-window change reveal fragile partitions. A dendrogram's height shows how unlike the merged groups were; it does not imply a probability that the grouping is true.

Cut the same average-linkage tree at 0.4 and 0.6, then compare cluster counts after removing the first and last five return weeks.

## Python pattern

Keep a distance matrix explicit so its units can be audited. Merge the closest pair, update the merged cluster by the selected linkage, and retain the sequence for a reproducible dendrogram. Use complete or average linkage when chaining is unacceptable.

```python
import numpy as np

x = np.asarray([[1.0, 0.8], [0.8, 1.0], [0.2, 0.3]], dtype=float)
finite = np.isfinite(x).all()
```

Build each merge from the cross-cluster distances, so complete linkage changes if even one far pair remains between two groups.

## Failure modes

Single linkage creates chains through one opportunistic bridge. Complete linkage can split one noisy asset away from a sensible group. Missing returns must not be filled implicitly, and a correlation matrix estimated on overlapping but asynchronous calendars can manufacture similarity.

A missing-price forward fill can make two securities appear correlated through identical stale values and cause an artificial early merge.

## Interpretation

Clustering correlation does not estimate causation or future co-movement. Report the return window, linkage, cut height and sensitivity to missing observations. When the hierarchy changes materially after rolling the window, say that the tree is descriptive history rather than a durable risk bucket.

A close merge says the return window was similar under the selected linkage; it does not show a common business cause or persistent risk factor.

## Quality checklist

Record the linkage and distance cut, compare rolling trees, and show individual pair correlations behind every surprising merge.

Construct a three-asset distance matrix 0, 0.2, 0.8; 0.2, 0, 0.7; 0.8, 0.7, 0. If average linkage merges the first two, the new height to the third is 0.75, whereas single linkage would use 0.7 and complete linkage 0.8. This simple change explains why one cut can produce the same official sector-looking pair under one linkage and split it under another. The merge list should preserve both leaf sets and every height. A dendrogram is then a reproducible summary of the distance choices rather than an invitation to choose whichever branch seems plausible after the event.

If one noisy weekly return moves the correlation from 0.8 to 0.2, the hierarchy can change more than a descriptive sector label. Re-estimate on neighbouring weeks, and if the surprising merge disappears, route it as instability rather than a durable risk bucket. Show the correlation-distance change numerically and record which holiday or missing-price rule moved the merge.

A final probe drops one volatile week and counts changed merges; stable leaf pairs deserve interpretation, while unstable heights stay exploratory.

The final dendrogram should list the cut height and the two cross-group pairs that made complete linkage decisive.
