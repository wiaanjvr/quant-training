# Stacking

## The committee's job

Stacking learns a meta-model from out-of-fold predictions. The base learners must never train on a row whose out-of-fold prediction will be input to the meta-learner, otherwise the committee learns from in-sample confidence.

An ensemble is not a complexity reward. Stacking learns when the linear model or tree is trustworthy. Its meta-features are not ordinary in-sample probabilities because each value must look like a true future base prediction.

## Mechanism

For fold $f$, fit base model $m$ on the other folds and write its predictions for fold $f$. The matrix $Z_{im}=\hat y_{i,m}^{OOF}$ trains the meta-learner, then all full-data base models generate $Z^{test}$. A regularised meta-model can be $\min_w\lVert y-Zw\rVert^2+\lambda\lVert w\rVert^2$.

An OOF matrix places the fold-k prediction in row k after that base model was fitted on every other allowed fold. The meta-model is trained on the completed matrix, then applied to fresh base predictions.

## Private-wealth use

Tobias's tree and linear downgrade models may specialise by company size. Stacking can learn trust in that pattern, but only if the meta-learner sees predictions generated outside each row's training membership.

A downgrade warning or analyst recommendation is a research aid. It does not execute a trade. OOF predictions [[0.1,0.3],[0.8,0.7]] can be combined by ridge weights. If both columns predict the second row well, regularisation may spread or shrink their weights rather than choose one unstable coefficient.

## Diagnostics

Verify that an OOF prediction cannot change when its own target changes, inspect per-model OOF calibration and regularisation, and compare stacking with equal blending and the best single model. Nested time or group validation is required for a model-selection claim.

Audit each OOF value's generating fold, column calibration, ridge curve and error correlation. Compare the stacked loss with equal-weight blending and the best single model on a later untouched period.

## Implementation pattern

```python
import numpy as np
z = np.array([[.1,.3],[.8,.7],[.2,.5]])
y = np.array([0.,1.,0.])
a = np.column_stack((np.ones(len(z)), z))
coef = np.linalg.solve(a.T@a + .1*np.eye(3), a.T@y)
```

The first coefficient is the unregularised intercept in this simple example. The two remaining coefficients are meta-weights, but their sign and magnitude require an OOF data-quality audit.

## Failure modes

Using in-sample base predictions gives the meta-model an inflated confidence feature. Tuning the meta-learner on the same OOF rows then reporting them as final test evidence leaks selection. Highly correlated OOF columns can create unstable coefficients.

A base prediction from a model trained on the same target row leaks the answer through confidence. Tuning ridge on the same OOF score then reporting it as final validation is a second leakage layer.

## Decision and limit

Stacking spends more fitting and adds a second model-selection layer. It should replace a simple blend only with reproducible held-out evidence and a manageable base model contract.

Use stacking only on a later period that proves the meta-model beats equal weight and the best base model. A small matrix with unstable weights should remain a research comparison.

## Audit checklist

Store the fold identity, OOF generation code, ridge value, intercept, meta-weights, out-of-fold calibration and nested or later selection result.

A worked OOF row stores which base predictions excluded that row's fold and which company group controlled the split. The ridge meta-learner sees those values only once; a fresh test row first receives predictions from the full base models and then uses the unchanged fitted coefficients.

If the OOF columns are nearly identical, ridge can assign one positive and one negative coefficient for numerical reasons. Inspect neighbouring regularisation values and fold weights; an unstable sign means the meta-model has not found a trustworthy specialisation pattern.

The final stack ledger should reproduce one row's OOF values from its omitted fold, then apply the saved intercept and weights to a fresh test row. It links leakage control, regularisation and decision loss in one trace. Without that trace, stacked confidence can be mistaken for a genuine specialisation. The row's fold and excluded label remain attached, as do the full-data base model versions and the regularisation path around the selected value. An adjacent ridge value can show whether the apparent specialist weights are stable, and an equal-weight prediction on the same row provides the direct complexity comparison for its exact target row value.
