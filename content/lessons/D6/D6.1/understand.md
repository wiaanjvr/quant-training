# Bagging

## The committee's job

Bagging redraws training rows with replacement and averages the base learners. The resamples expose sampling instability; averaging mainly reduces variance when residuals are not perfectly correlated.

An ensemble is not a complexity reward. The bagging unit is a bootstrap model prediction for one downgrade row. Tobias needs the model list to be repeated without a fifth of the watch list changing merely because the resample changed.

## Mechanism

For $B$ models with prediction $\hat f_b(x)$, a regression bag is $$\hat f_{\rm bag}(x)=\frac1B\sum_{b=1}^B\hat f_b(x).$$ If a single model has variance $\sigma^2$ and pairwise prediction correlation $\rho$, the average variance is $$\sigma^2\left[\rho+\frac{1-\rho}{B}\right].$$

Each bootstrap is drawn only from rows available in the training block; group and time constraints stay attached to the sampled index. An out-of-bag score must not use a grouped company duplicated across training and evaluation.

## Private-wealth use

Tobias's downgrade list should not change a fifth merely because one sample was drawn. Bagged vote shares expose instability, while the final allocation decision still requires calibrated, untouched-period evidence.

A downgrade warning or analyst recommendation is a research aid. It does not execute a trade. Three trees predict 0.1, 0.3 and 0.5 for the same downgrade; the bag prediction is 0.3. If the full-sample variance is 0.04 and predictions are almost identical, adding fifty trees has little room to reduce error correlation.

## Diagnostics

Compare held-out loss with the mean loss of the individual base learners and with a non-ensemble baseline. Inspect out-of-bag predictions, variation across seeds and the fraction of unique rows in each bootstrap. A large reduction in sample variance does not prove reduced future error.

Inspect per-tree losses, average committee loss, OOB errors, disagreement and seed sensitivity. The useful question is not how many trees voted, but whether their errors cancel on untouched dates.

## Implementation pattern

```python
import numpy as np
predictions = np.array([[.1,.8],[.3,.6],[.5,.4]])
bagged = predictions.mean(axis=0)
disagreement = predictions.var(axis=0)
```

Rows are model predictions and columns are class probabilities. The mean keeps the probability unit, while the variance reports model instability rather than calibrated uncertainty.

## Failure modes

Perfectly correlated trees gain little from more bags. Oversampling a fragile temporal row structure breaks origin order, and class imbalance can disappear from a bootstrap sample. OOB evaluation is invalid when grouped or temporally related rows were sampled into overlapping bags without controls.

Repeated rows can preserve a single company's bias in many trees. Bagging a panel with future quarters in the sampled pool also lets temporal relationships recur across the OOB boundary.

## Decision and limit

Bagging can lower variance, not systematic bias or bad labels. Report the base learner, number of bags, seed, OOB construction and held-out loss before recommending a committee.

Use a bag only if held-out committee loss beats the individual mean and a transparent baseline by more than its sampling variation. Otherwise retain the base model and report the instability that prompted the experiment.

## Audit checklist

Save bootstrap indices, seed, base learner, row groups, OOB construction, model count, Brier loss and disagreement by date. Re-run a neighbouring seed before changing the watch list.

A worked bag repeats three predictions for a company and writes the averaged probability beside its individual model variance. Moving from one to ten bags should leave the mean target unit unchanged while revealing whether the standard error falls. The watch list is altered only if the final held-out probability crosses the fixed rule, not because a resample happened to move one row.

A bootstrap containing the same rare downgrade label five times can produce lower variability without independent support. Compare unique row counts and grouped company coverage, and retain a row-level failure note when diversity comes from duplication rather than independent evidence.

Before handover, list one changed company and show how its probability moved across trees, then show the fixed averaged probability and OOB outcome. The individual dispersion supports a stability claim; the committee mean alone only hides where the variance came from. This trace links the bootstrap mechanism to the operational watch-list rule and identifies which seed and sample generated the observed movement. The same company can then be traced through a neighbouring resample with its original fold membership intact and target unchanged.
