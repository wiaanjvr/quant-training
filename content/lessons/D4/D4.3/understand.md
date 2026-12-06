# DBSCAN and Gaussian mixture models

## The decision before the algorithm

Allowing density holes and probabilistic soft membership where K-means cannot. For this lesson the observation is a portfolio vector that may belong to dense, sparse or overlapping regions; the output will be interpreted by
Camille when she reviews sparse or boundary portfolios. A noise label is meaningful only under the chosen radius and scaling, and a responsibility is meaningful only under the component model.

## Mechanism

DBSCAN counts neighbours within radius $\epsilon$. Core observations have at least min_samples neighbours and expand connected density regions; border points join a region without expanding it; observations reached by no core point become noise. Gaussian mixtures instead allow every point a probability under several covariance models.

For a mixture component $j$, density is $$f_j(x)=\mathcal N(x;\mu_j,\Sigma_j)$$ and its responsibility is $$r_{ij}=\frac{\pi_jf_j(x_i)}{\sum_k\pi_kf_k(x_i)}.$$ The covariance can describe elongated or overlapping groups. Responsibilities sum to one, while DBSCAN label $-1$ means no density-reachable core region.

Two weighted likelihoods 0.6 and 0.2 at weights 0.5 become responsibilities 0.75 and 0.25 after normalisation.

## A private-wealth working example

Camille can use DBSCAN to isolate client portfolios that do not fit any dense model-book family, and a GMM to describe overlap between plausible types. An unusual family office mandate may be legitimate and important, so noise is routed to human judgement rather than rejected.

At epsilon 0.3, points 0 and 0.2 have two neighbours each while point 5 has one, so a minimum of two creates a core pair and leaves point 5 as noise.

## Diagnostics

DBSCAN's k-distance plot can suggest an epsilon, but the min_samples setting and scale determine the answer. A GMM is diagnosed with log-likelihood, BIC and component stability; the best in-sample likelihood is not enough because every extra component can overfit. Soft assignments near 0.5 are more honest than hard membership.

Inspect a k-distance knee beside GMM BIC; a knee at 0.3 does not rescue a covariance component with one observation.

## Python pattern

Compute a full distance matrix for the small worked problem, then expand core-point queue. For a GMM, work in log density space to avoid underflow, subtract the largest log weight before exponentiating, and normalise responsibilities row by row.

```python
import numpy as np

x = np.asarray([[0.0, 0.0], [0.2, 0.0], [5.0, 5.0]], dtype=float)
finite = np.isfinite(x).all()
```

Expand a core point only once and add newly reached core neighbours to a queue; for the mixture, normalise after multiplying likelihoods by positive weights.

## Failure modes

DBSCAN struggles when a single epsilon must cover dense and sparse regimes. A GMM's covariance can collapse onto one point, and an unregularised covariance grows with field count. Neither method justifies calling a noise label fraud or a low responsibility an error without a separate review process.

A single epsilon may call the dense branch core and the sparse branch noise; adding GMM components can fit both while collapsing one covariance onto one row.

## Interpretation

Density is defined by the feature scale and observation window. Report epsilon, min_samples, covariance type, convergence and component size. An unusual portfolio is a question for an adviser, not evidence of wrongdoing, poor suitability or future loss.

Noise and 0.51 responsibility both send different questions to an adviser, but neither label is a fraud verdict or proof of mandate breach.

## Quality checklist

Save epsilon, min_samples, scaling, covariance choice and smallest component; route every noise row and ambiguous responsibility to review.

For epsilon 0.3 with points 0, 0.2 and 5, min_samples 2 makes the first two a density component and the third a noise point. If the only point at 5 is legitimate, expanding epsilon past 4.8 reaches it and destroys the sparse-region claim. In a GMM, equal-weight likelihoods 0.6 and 0.2 give 0.75 and 0.25 responsibilities; changing one covariance to make both likelihoods 0.1 gives 0.5 and 0.5. Neither transform should be hidden. Return the density neighbours, component mass and uncertainty so a reviewer can see why a portfolio was routed or why no hard assignment is safe.

Changing epsilon from 0.29 to 0.31 can turn one edge point into a core neighbour and expand an entire cluster. A GMM responsibility near 0.5 is a different failure boundary: report both components instead of allowing a rounding rule to create certainty. Retain the affected point's actual neighbourhood count and likelihoods so the review can distinguish a distance border from posterior ambiguity.

A final probe moves epsilon and the covariance regulariser one plausible step and counts changed noise or ambiguous rows before naming a model family.

The final density report should pair each noise point with its neighbours and each boundary point with posterior ambiguity.
