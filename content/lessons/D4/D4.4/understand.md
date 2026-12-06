# PCA and dimensionality reduction

## The decision before the algorithm

Reducing vendor fields into orthogonal statistical factors without learning from the test set. For this lesson the observation is a vendor-feature matrix with a training-period covariance; the output will be interpreted by
Tobias when he compares representations. The mean and loadings must be saved before a held-out row is projected.

## Mechanism

Principal component analysis centres the training matrix, finds orthogonal directions that maximise variance, and projects observations onto a smaller basis. A train-only standardisation and PCA fit are required because scale and covariance are learned parameters.

For centred training matrix $X$, the eigendecomposition $X^\top X/n=V\Lambda V^\top$ yields component loadings in $V$. Scores are $XV_k$, reconstruction is $XV_kV_k^\top$, and relative explained variance is $$\frac{\sum_{j=1}^k\lambda_j}{\sum_j\lambda_j}.$$

If singular values are 3 and 1, one component retains $9/(9+1)=90\%$ of training variance, not 90% predictive accuracy.

## A private-wealth working example

Tobias can compress 400 correlated vendor fields into a compact representation for research. Before describing a component as quality or value, he needs a stable loading, a defensible economic interpretation and a test period that was absent from the fit.

For [0,0], [1,2] and [2,4], a one-component reconstruction can be exact because all points lie on one line through their mean.

## Diagnostics

Use a variance target or predictive validation to choose k; 'almost 100%' can preserve noise if a raw field dwarfs useful signals. Inspect loadings, reconstruction error and score distribution. A component is a mathematical combination, not automatically an economic factor with a stable sign or name.

Fit the mean on training rows, project the test row, and compare its reconstruction error with a no-PCA baseline before reading test variance.

## Python pattern

Centre a training matrix, compute singular value decomposition, retain $V_k$, and reconstruct by a matrix multiplication. Apply the training mean and loadings unchanged to the test matrix. Reverse transformations are for audit; the reduced scores are the model input.

```python
import numpy as np

x = np.asarray([[0.0, 0.0], [1.0, 2.0], [2.0, 4.0]], dtype=float)
finite = np.isfinite(x).all()
```

Call singular value decomposition on the centred training matrix, then apply the saved loadings to test rows without refitting their mean.

## Failure modes

Fitting PCA on the whole panel leaks test-period covariance. Constant columns cause unstable loadings. A covariance estimate on more fields than observations is rank-deficient, and independently scaling train and test sets changes the feature metric rather than removing leakage.

A nearly constant field creates unstable sign and scale in loadings, while fitting on the whole vendor table lets held-out covariance choose the factors.

## Interpretation

Explained variance is descriptive. It neither proves predictive value nor guarantees the retained subspace contains decision-relevant variation. Report the training dates, standardisation statistics, retained components, cumulative variance and out-of-sample reconstruction error.

A 95% component is a variance summary in the train metric. A tiny omitted residual can contain a release or reporting feature important to a downstream model.

## Quality checklist

Persist train mean, loading signs, retained rank and test reconstruction error so another analyst can reconstruct the projection from one row.

On matrix [[0,0],[1,2],[2,4]], the covariance rank is one and a single loading reconstructs every row after mean centring. Add [2,3] and the residual appears: a second component can remove it, but that new component may be describing the sample's bend. Explained variance 0.99 with 400 fields can therefore retain many vendor combinations that are numerically loud yet irrelevant to a later model. Compare held-out reconstruction and prediction downstream. A component's sign is arbitrary; report the loading pattern and retain the train mean rather than forcing a human label onto a sign-flipped axis.

Two highly correlated vendor fields can invert their loading signs under a small sample change while preserving the same reconstructed subspace. Judge reconstruction and downstream prediction, not the sign of a named component, and document the field aliases. A near-zero component singular value also makes a rank choice unstable, so include the neighbouring rank's reconstruction error rather than selecting on a visually smooth scree.

A final probe reconstructs one held-out vendor row under rank k and k+1, exposing whether the added factor removes predictive noise or merely sample variation.

The final factor note should show held-out residual by rank and preserve the exact training fields behind each loading.
