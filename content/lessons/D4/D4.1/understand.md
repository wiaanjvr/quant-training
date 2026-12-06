# K-means

## The decision before the algorithm

Partitioning portfolio vectors with K-means and showing whether the selected k is stable. For this lesson the observation is a portfolio's standardised allocation, liquidity and risk vector; the output will be interpreted by
Camille when she reviews portfolio families. The centroids are reference-period coordinates, so a changed mandate date requires a new fit or a clearly stated projection.

## Mechanism

K-means assigns each row to the nearest centroid, recomputes each centroid as its members' mean, and repeats until assignments stop changing. Squared Euclidean distance is therefore both the objective and the reason scaling matters.

If $z_i$ is the cluster for portfolio $i$ and $\mu_j$ is centroid $j$, Lloyd's updates minimise $$J=\sum_i \lVert x_i-\mu_{z_i}\rVert_2^2.$$ The assignment step chooses $z_i=\arg\min_j\lVert x_i-\mu_j\rVert^2$; the centroid step sets $\mu_j$ to the arithmetic mean of rows assigned to $j$.

With points [0, 2] and [10, 11] and centroids [0, 0] and [10, 10], assignments are immediate and the squared costs are 4 and 1.

## A private-wealth working example

For Camille, a cluster can reveal portfolios with similar allocation, liquidity and currency exposure, but it is not a suitability label. A client can change behaviour while retaining the same mandate. The firm should name the features and timestamp the construction before using a map in an advisory conversation.

Suppose portfolio values [100, 0] and [0.10, 0.12] use raw GBP millions and allocation weights. Standardising turns those units into comparable feature deviations before distance is calculated.

## Diagnostics

Inertia alone must fall as k increases, so choose k by the elbow only when the marginal fall is visibly useful and stable across seeds and subsamples. The silhouette compares a point's average within-cluster distance with its nearest other-cluster distance. Positive adjusted Rand agreement across resamples is evidence of repeatable membership, not proof that the clusters are economically meaningful.

Run k = 2 and k = 3 on three seeds; a fall in inertia from 120 to 80 matters more if only the same row changes membership under k = 3.

## Python pattern

Use an explicitly scaled array, initialise more than once, retain best low-inertia runs and inspect all centroids. The small implementation below uses squared distances and leaves empty clusters at their previous position so a failed cluster cannot corrupt the entire run.

```python
import numpy as np

x = np.asarray([[0.0, 0.0], [0.0, 2.0], [10.0, 10.0]], dtype=float)
finite = np.isfinite(x).all()
```

The update is assignment followed by centroids; if a centroid receives no rows, retain its previous position rather than taking a mean of an empty array.

## Failure modes

Unscaled currency, volatility and allocation fields put the largest unit in charge. Empty clusters can move a centroid arbitrarily. A local optimum can make one seed look better than another, and a k forced on drifting portfolios can turn a convenient partition into a false client taxonomy.

A cash field in GBP millions can overwhelm decimal equity weights and cluster by wealth size. Scaling by test-period variance would also leak the later client population.

## Interpretation

A good silhouette says the rows are separated in the chosen feature geometry. It does not say the groups persist, represent coherent businesses, or identify a better investment. Report k sensitivity, seed sensitivity and unassigned or small clusters alongside any client-facing description.

The final cluster count describes a feature geometry. It does not tell Camille that a client has changed suitability or that a rebalance will improve outcomes.

## Quality checklist

Choose k after recording inertia, silhouette and membership stability; compare centroids with a simple official-model assignment before sharing names.

A useful worked path starts at centroids [0,0] and [10,10]. Points [0,2] and [10,12] have costs 4 and 4; updated means [0,1] and [10,11] reduce that total to 2. A second start [5,5] and [5,6] can converge to another assignment, which is why one best-looking seed is not the answer. Track the empty-cluster branch explicitly because Lloyd updates otherwise call a mean on no members. Report the winning labels and whether a one-seed perturbation changes a client's group. A centroid movement of zero after assignments stabilise is a convergence fact, while a small economic interpretation of the new group still requires external evidence.

A ten-million-pound cash client can land beside a smaller client with identical percentage allocation only after portfolio-value scaling. If the raw sizes create two centroids, compare silhouette and inspect the centroids; the apparent client type may be a unit error. The failure is corrected by standardising the features, not by choosing the k value whose plot looks balanced. Recompute the assignment after scaling and show that the same decimal allocation pair now has nearly equal distance.

A final probe changes one feature scale by 10% and counts moved assignments; persistent broad membership is more useful than a perfect centroid picture.

The final centroid table should name every small cluster and the distance that made its closest alternative competitive.
