# Voting classifiers and model combinations

## The committee's job

Voting and forecast combination aggregate predictions. Diversity matters because an average of highly correlated errors behaves like the winning model, while an equal-weight committee can suppress estimation error from selecting a winner.

An ensemble is not a complexity reward. The committee includes analyst and model probability outputs for one downgrade date. It should reveal whether their errors cancel or repeat the same accounting narrative.

## Mechanism

Hard voting chooses the class with the largest label count. Soft voting averages calibrated probabilities: $\hat p(y\mid x)=\sum_m w_mp_m(y\mid x)$. For two equally weighted forecast errors with variances $\sigma_i^2$ and correlation $\rho$, the average variance is $(\sigma_1^2+\sigma_2^2+2\rho\sigma_1\sigma_2)/4$.

Every voter predicts the same held-out row at the same release cutoff. Hard votes use fixed class outputs; soft votes require calibrated class probabilities and one weight vector.

## Private-wealth use

Eleanor's committee gains value only if analyst and model errors cancel. If all opinions repeat the same accounting feed, the average is repetition rather than diversification.

A downgrade warning or analyst recommendation is a research aid. It does not execute a trade. Probabilities [0.8,0.2], [0.7,0.3] and [0.1,0.9] average to [0.533,0.467], a soft majority for the first class. The third model remains visible even though the final hard vote agrees with the first two.

## Diagnostics

Check class-count versus probability voting, calibration and error correlation. Compare equal weight to the best single model on the same untouched dates. An average should improve or preserve MAE before cost, not simply look different.

Compare hard and soft voting, equal weights and the best single calibrated model. Error correlation and calibration error explain whether an average is diversity or repeated confidence.

## Implementation pattern

```python
import numpy as np
p = np.array([[.8,.2],[.7,.3],[.1,.9]])
soft = p.mean(axis=0)
label = np.argmax(soft)
```

The mean preserves the two-class probability sum only when every voter is calibrated on the same class order. A swapped class order would produce a correct-looking row with the wrong label meaning.

## Failure modes

Averaging uncalibrated class probabilities over-counts an overconfident model. Correlated analysts and models may share the same data error. A hard tie rule must be fixed before the batch; otherwise it can be selected to manufacture the wanted result.

Three analysts reading the same vendor note are not independent voters. One highly confident uncalibrated model can also dominate soft voting and turn a balanced committee into a brittle threshold.

## Decision and limit

A simple average is a strong benchmark, but it is not guaranteed to beat a better-calibrated single model. Cost and governance are considered after predictive evidence.

Select the average only when locked loss or Brier score beats the strongest calibrated single model and the error correlation offers a plausible mechanism. Otherwise keep the simpler model and show the committee disagreement.

## Audit checklist

Retain voter identity, class order, calibration result, vote counts, weights, tie rule, error correlation and best-single baseline on the shared target rows.

A worked committee writes each class count and soft probability for the same company. The hard vote selects the majority class, while the soft vote averages the calibrated positive-class probabilities. Showing both makes an overconfident probability model or an exact tie visible instead of burying it inside one label.

A majority of three correlated analysts may repeat one accounting error. Measure their pairwise residual correlation and compare an independent model; a 3-to-0 vote is not stronger evidence when the inputs are copies of the same vendor conclusion.

A reviewable output places each hard class and calibrated probability beside the combined row. When the hard and soft decisions disagree, the firm can inspect calibration rather than treating a nominal majority as stronger than the underlying model evidence. The final note names which voter changed the result and the exact tie rule or class ordering. It also reports pairwise residual dependence for that company and a one-voter-removed comparison. If the combined label survives the removal, the committee has limited dependence on one participant; if not, the weight or abstention rule must be reported. The raw vote count and probability average should agree with the final threshold in a worked row, using the same release cutoff and calibrated class target exactly once.
