# The client book map

## Eleanor's specification

Eleanor wants to know which portfolios genuinely follow a model, which have drifted, and which do not
resemble a dense family of client portfolios. This is a map of a point-in-time portfolio book, not a
recommendation engine. The final deliverable must connect raw allocation and risk features, a
dimensional reduction, a clustering result, an outlier distance and an evidence-limited decision.

Start with one row per client portfolio at the agreed date. Use exposure weights, duration, liquidity
coverage, currency mix and recent volatility in comparable units. Do not include client suitability
labels as clustering inputs if the point of the exercise is to test those labels. Missing values require
a defined population rule rather than a convenient row drop.

## Building the representation

Fit preprocessing on the reference sample only. Centre and scale continuous fields, encode categorical
mandates before PCA, and retain enough dimensions for the chosen variance target. Principal components
are statistical coordinates, not economic names. The loadings and reference mean are part of the
deliverable because another date can otherwise not be projected into the same map.

Compare a representation with a small number of raw, interpretable features. If the cluster result exists
only in the component space and disappears after changing scale or component count, its evidential claim
is narrow. A low-rank representation also reconstructs legitimate relationships imperfectly, so the
reconstruction residual belongs in the outlier check.

## Clustering without false certainty

K-means supplies the prototype map, but it assigns every portfolio even when the nearest family is far
away. Use several k values and starts. Report inertia, minimum cluster size and member stability across
date subsets. A hierarchy is a second check on the relationship among centroids. GMM responsibilities
can show portfolios near a boundary, while DBSCAN-style density can identify records outside any dense
core.

A client map that forces all rows into one of five official model portfolios is not useful merely because
it agrees with the mandate sheet. The interesting evidence is the distance from the assigned model,
membership uncertainty and a change from the prior period. Report these facts to Camille as review
questions rather than reclassification instructions.

## Drift, noise and visualisation

For every portfolio, retain the nearest-centroid distance and the reference period's 95th-percentile
distance. A value above that threshold is a drift or density flag under the stated map. It must not be
called unsuitable. Check the unit, decomposition, cash movement and pending trade dates before any
human action.

t-SNE and UMAP may help an adviser explore the map, but their axes are not allocation or risk units.
Use the original dimensions and centroid distances to support the finding. A beautiful isolated island
can be a visual artefact, and equal-looking gaps cannot be interpreted as equal portfolio differences.

## Decision and monitoring

The final report must reproduce the preprocessing parameters, k, seed, centroids, stable group sizes and
the queue of unusual portfolios. It must separate:

* **model followers:** portfolios inside a dense, stable cluster and close to their prior assignment;
* **drift candidates:** portfolios whose nearest-centroid distance or membership changed enough to review;
* **noise or sparse cases:** portfolios with no robust dense group or a distance above the locked threshold;
* **uncertain boundaries:** portfolios with two plausible centroids.

Recommend a review action only when the evidence survives sensitivity. If cluster membership depends on
one seed or a small date change, recommend monitoring rather than changing a client model label. Do not
infer suitability, expected return, loss or behavioural intent from membership. The map is a controlled
triage representation and becomes stale as mandates, cash flows and markets change.

## Submission evidence

Part 1 must show that a later portfolio is transformed with the saved reference mean and loadings. Part 2
must expose nearest distances and empty cluster sizes so a forced assignment cannot hide a weak region.
Part 3 must test the final distance and membership-change thresholds after the map is frozen. Keep the
three outputs linked by portfolio identifiers and a single reference date. A reviewer should be able to
recompute one client's distance without reopening the feature pipeline, and should see the prior label
alongside the new label. If the pipeline cannot reproduce that chain, the visual map is not ready for the
firm even when the plot is aesthetically compelling.
