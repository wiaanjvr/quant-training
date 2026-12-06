# Autoencoders

## The decision before the algorithm

Using a bottleneck to identify jointly implausible records by reconstruction error. For this lesson the observation is a standardised fundamentals row and its low-rank reconstruction; the output will be interpreted by
Tobias when he investigates jointly implausible fundamentals. The threshold must be estimated from a normal point-in-time population, not from rows known to be defective.

## Mechanism

An autoencoder maps an input to a lower-dimensional code and reconstructs it. With linear encoder and decoder and squared loss, the optimal bottleneck spans the principal-component subspace. Non-linear networks can model curved manifolds but require enough normal examples, regularisation and an untouched validation period.

The mean squared reconstruction loss is $$L=\frac{1}{n}\sum_i \lVert x_i-\hat x_i\rVert_2^2.$$ For linear encoder $W$ and decoder $V$, $\hat X=XWV$ is low rank. At the fixed rank, squared reconstruction is minimised by PCA. A separate normal-data threshold maps per-row loss $e_i$ into an alert.

For a row [3, 5] rebuilt as [2, 5], squared reconstruction error is 1; the error is in standardised feature units, not a probability.

## A private-wealth working example

Tobias's rising-sales example can be caught only if the usual relationship among sales, receivables and inventory was learned from clean, point-in-time statements. The alert should identify which fields carry the residual rather than merely announcing a global error.

Training rows where sales, receivables and inventory follow one plane can reconstruct [2,1,3], while [2,-1,5] carries a residual despite each field being finite.

## Diagnostics

Compare reconstruction error with simple robust distances and PCA. Inspect errors by feature and client segment. Choose the alert threshold on normal validation data or by review capacity, then keep one period for evaluation. Training an autoencoder on all records teaches the detector the anomalies it is meant to find.

Compare rank-one reconstruction with rank two and PCA on held-out normal statements; retain the bottleneck only if its residual ranking is materially cleaner.

## Python pattern

Compute train mean and linear PCA loadings, project to the bottleneck, and reconstruct on training and held-out rows. The error per row is a vector norm. Threshold it using only training-normal or validation data, then report threshold, rank and unreviewed uncertainty.

```python
import numpy as np

x = np.asarray([[1.0, 2.0, 3.0], [2.0, 4.0, 6.0], [2.0, 1.0, 5.0]], dtype=float)
finite = np.isfinite(x).all()
```

Reconstruct from scores times loadings and calculate one row norm per observation; return a threshold separately from the residual vector.

## Failure modes

A wide network reconstructs every observation, including errors. A tiny bottleneck reconstructs none of the legitimate variation. Scaling each test column independently changes meaning. Joint impossibilities may be legitimate business changes, so alerting requires field-level explanation.

A large decoder can memorise corrupt training rows, and a bottleneck of zero would not be a useful detector because every normal relationship is lost.

## Interpretation

High reconstruction error says the row is poorly represented by the normal training manifold. It does not prove the filing is wrong, and a network can learn bias from the reference population. Keep PCA and rule-based baselines when the bottleneck adds no validated value.

High error ranks the row against the normal manifold. The follow-up must compare reported field values and filing provenance before calling it false.

## Quality checklist

Record normal-data threshold, rank, scaling, row reconstruction error and PCA baseline before any review decision is made.

Take a line x2=2x1 and a rank-one decoder. Rows [0,0],[1,2] and [2,4] reconstruct with zero error, but [2,1] lies off the line and acquires residual. A rank-two decoder can fit this four-row training set perfectly, illustrating why a larger network is not automatically a better anomaly detector. Evaluate error on untouched normal statements, compare the residual threshold with PCA and inspect which field drove the error. The detector's bottleneck is a hypothesis about normal joint relationships, not a certificate that an unusual legal filing is incorrect.

A statement with one bad inventory value may reconstruct accurately when its other fields dominate the bottleneck. Feature scaling and per-field residuals are required to see the defect, while a single global MSE can conceal it under larger cash-flow variance. Compare the residual to the same field's normal percentile and show the reconstructed value, or the alert cannot identify what the analyst is meant to inspect.

A final probe perturbs one standardised field and watches its per-feature residual, proving that the bottleneck responds to joint structure rather than only a global mean.

The final anomaly report should publish reconstructed values and the field residual that made a statement leave the normal manifold.
