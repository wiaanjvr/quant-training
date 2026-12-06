# Cross-validation

## A split is an information statement

Two random train-test splits rank the dividend models differently. Tobias is not asking for one more split. He wants to know which validation design answers the research question and how uncertain the resulting ranking is. Cross-validation repeatedly assigns observations to train and validation, but its credibility depends on the observations assigned together.

In ordinary K-fold cross-validation, the sample is partitioned into $K$ folds. Fold $k$ is validation once while the other $K-1$ folds are training. The mean cross-validated loss is

$$
\bar L_{CV}=\frac{1}{K}\sum_{k=1}^{K}L_k.
$$

A fold standard error often reported as $s_L/\sqrt K$ is a summary, not a licence to treat financial folds as independent trials. Consecutive quarters, overlapping company exposures and one market regime may share most of their uncertainty.

## Choose a grouped or time-aware boundary

If the deployment claim is "will this model work for a new company?", use group validation and keep every issuer wholly in train or test. If the claim is "will it work next quarter?", use expanding or rolling dates in which the model train window ends before each validation window. A forecast model should not train on the crisis after the crisis it claims to predict.

Expanding time CV begins with at least a meaningful historical base and advances through validation blocks. A fixed rolling window can test adaptation when old relationships should decay. The exact choice must be stated before scores are compared. Do not average a random-fold result and a future-fold result into one number when they answer different questions.

Pipeline fitting belongs inside each split. Feature scaling, missing-value rules, target encodings, feature selection and hyperparameter choice are learned again. The cross-validation helper is responsible for reusing the whole estimator with the correct training rows.

## An expanding-window example

With 120 ordered monthly rows and four validation folds after 40 initial training rows, 80 testable rows remain. Divide them into four equal blocks of 20:

| fold | training rows | validation rows |
|---|---|---|
| 1 | 0-39 | 40-59 |
| 2 | 0-59 | 60-79 |
| 3 | 0-79 | 80-99 |
| 4 | 0-99 | 100-119 |

Each fold trains only on the past and predicts the next unseen block. A leakage audit can check the last train date against the first validation date. For a group split, the table instead records which company ids were withheld and verifies no issuer crosses the boundary.

## What fold dispersion means

Suppose paired candidate-minus-baseline gaps are -0.01, 0.02, 0.03, 0.04 and 0.01. The average is 0.018. The fold values disagree but the candidate is mostly positive. Compare the paired difference in each fold, not a mean candidate and mean baseline from different aggregation decisions. Estimate a standard error, inspect worst periods and consider the number of economically distinct regimes.

If a single positive fold drives the average and the other four are negative, a mean hides the pattern. If all five differences are 0.01, the mean is consistent but tiny; ask whether 1 percentage point of classification score or margin error changes a decision after costs. Statistical variability and economic materiality are different checks.

## Nested selection

Cross-validation used to choose a model cannot also be reported as untouched final evidence. When a grid of depths, penalties or features is searched, an outer fold should wrap the whole selection procedure. Each outer training side runs inner CV and chooses a setting; the corresponding outer test estimates that tuned procedure. This is slower but answers the right question.

Random seeds belong to each splitter and estimator. Grouped and time CV may have zero randomness, while a random forest does not. Record both.

## A bounded firm conclusion

The best use of CV is a reproducible comparison under the exact stated generalisation claim. It can rank models through several market periods and identify unstable ones. It cannot create more independent markets or show that a historic fold survives an unobserved regime. Tobias should see the fold-level gaps, baseline, standard deviation, grouping rule and selection budget with the mean.

A model that passes only one favourable holdout does not earn a deployment change. A design that is weak on average but stable in the intended subgroup may still be operationally useful, while a larger but volatile gain can require further observation. The decision remains conditional on the evidence period and the firm's existing process.
