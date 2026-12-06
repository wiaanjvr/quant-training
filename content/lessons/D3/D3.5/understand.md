# Gradient boosting

## Fit the error that remains

The random forest is stable but misses subtle cases. Gradient boosting builds a sequence in which each weak learner corrects the current ensemble:

$$
F_m(x)=F_{m-1}(x)+\nu h_m(x).
$$

The learner $h_m$ approximates the negative gradient of the loss with respect to the current prediction. The learning rate $\nu$ shrinks its contribution. For squared error, fitting the negative gradient is fitting the residual $y-F_{m-1}(x)$. For log loss, the residual is a probability-scale gradient; a leaf still represents a local correction.

A score of 0.6 with a fitted weak prediction 0.4 and learning rate 0.1 becomes $0.6+0.1(0.4)=0.64$. Later learners add to the same score rather than averaging independent models.

## Shrinkage and early stopping

Slow learning with a small $\nu$ may need more rounds but lets the ensemble adjust cautiously. Fast updates can fit each residual noise point. Maximum depth, minimum child weight or leaf size, and the number of trees all control the effective interaction and variance.

Early stopping monitors an out-of-fold validation loss and stops after a patience period. That validation set has selected the number of trees and is no longer untouched final evidence. It must be inside training or a nested choice if an independent outer period is required.

## A squared-loss example

Start with a constant mean prediction. At the first round:

| observation | target | current | residual |
|---|---:|---:|---:|
| A | 0.8 | 0.5 | 0.3 |
| B | 0.1 | 0.5 | -0.4 |

A shallow tree fits residuals 0.3 and -0.4, perhaps using a feature that separates them. With $\nu=0.1$, its leaf updates are 0.03 and -0.04. The new prediction is closer to each target. A second tree can fit the new residuals. Errors of the final ensemble are the evidence, not the number of rounds.

## Boosting is not a random forest

A random forest averages mostly independent bootstrap trees and is usually stable with many trees. Boosting learns sequentially, so later trees depend on the mistakes of earlier ones. A single incorrect target, regime or leaked feature can shape several subsequent rounds. Class imbalance affects the chosen gradient and must be represented in the loss or weights and in validation metrics.

Gradient boosting can overfit in both training and validation if many configurations are compared. Keep model settings and stop rule on a declared search budget.

## Inspect the residuals

Plot or tabulate validation residuals by company, sector and time. If a tree sequence gradually removes training error while a new quarter deteriorates, stop and reconsider the feature distribution. A low mean residual can hide one class of material missed cases.

Feature importance from boost gain has the same split-cardinality caveat as trees. Permutation importance on held-out later data is often more directly tied to prediction. ICE and partial-dependence charts remain model descriptions, not causal interventions.

## A tuned research process

Select the learning rate, depth, number of rounds and regularisation with the same time-aware folds and baseline. A small rate with 500 rounds and a larger rate with 80 rounds are candidates in one search, but trial and compute budgets should be comparable. Record the final early-stopping iteration and validation curve.

The method is valuable when smooth combinations and sequential correction predict better than a forest. It is dangerous when it memorises residual exceptions. A model that "catches subtle cases" can be praised only if the cases survive a later period and the output remains calibrated.

## Use boundary

A boosted watch-list probability can support research prioritisation. It is still trained on sampled histories and sensitive to data quality. The firm needs to state the loss, calibration, stopping fold, baseline and regime limitation. It should not claim that successive residual corrections have discovered an economic mechanism.

An accurate historical ensemble does not autonomousli authorise a trade, downgrade or client message. It supplies a ranking or probability for the analyst process, with the same obligation to consider costs and suitability as every other model.

## Read successive trees as a correction history

Keep residuals or negative gradients after rounds 1, 10, 50 and the selected stopping round. Show one issuer that first improves and later moves in the wrong direction as weak learners become more local. The learning-rate path and loss curve will reveal whether additional rounds help a broad miss or fit exceptions. This trace is more informative than a final feature-importance plot alone. It also lets a reviewer test that early stopping consumed the monitored fold and that an untouched later period remains available for the model-selection procedure.
