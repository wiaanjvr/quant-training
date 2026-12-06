# The classifier bake-off

## Compare procedures, not vendors

Tobias wants one downgrade-classification procedure for the research watch list. The candidates are KNN, Naive Bayes, a pruned tree, random forest, gradient boosting and SVM. Each has a plausible strength, but a fair choice requires one target, one point-in-time feature pipeline and one sequence of time-aware folds. Different random holdouts or unequal tuning budgets are different experiments, not competing scores.

Part 1 calculates an imbalance-aware F2 score from true positives, false positives and false negatives. Accuracy is retained only as a diagnostic because a majority downgrade label can overwhelm the rare positive class. F2 places more weight on recall when missing a genuine downgrade costs more than an extra analyst review. That weighting is a stated business choice, not a property of any library.

## Make the folds comparable

Part 2 receives the candidate fold scores and one baseline fold vector. Pair the candidate and baseline at each calendar period. Report the mean paired gap and its standard error, then inspect the worst fold. A candidate with one lucky quarter and several losses should not be preferred because its average rounds upward.

The model families also need comparable complexity. KNN requires a controlled K and scaling path; Naive Bayes needs smoothing and the class prior; trees need pruning; the forest and boosting models need round and feature-subset settings; SVM needs C and gamma. Use the same number of inner trials for each procedure or explicitly model the unequal budget. The final outer fold estimates the complete tuned procedure.

## Refusal tests

Part 3 can refuse a model for reasons that a score cannot repair. KNN can be rejected when neighbour rows cross the decision date. Naive Bayes can be rejected when the fitted rare-event prior gives unusable false alerts. A tree or forest can have unstable impurity reasons. A boosting library can be uncalibrated or categorically unsafe, and a flexible SVM can rely on most of the tiny training sample as support vectors.

Interpretability must be more than a feature ranking. Check permutation importance on the later fold, PDP support and, for KNN, the actual analogue companies. Where explanations disagree sharply by period, report the instability instead of choosing a convenient diagram.

## The model-choice rule

Eligible candidates satisfy the minimum paired gain over the baseline, remain within the fold-noise and calibration limits, and have clear enough reasons for review. Select the best eligible procedure under the stated operating complexity rule. If none passes, the baseline is a valid output.

The returned `refusal` field names why a candidate was excluded. A small library runtime or a slightly higher mean is not enough if its categorical preprocessing or trial budget is unfair. The code therefore keeps both the selected model and the evidence for the next-best refusal.

## Investment limit

The winner becomes a downgrade watch-list research model. It does not prove that a company will be downgraded or that a holding should be sold. The model outputs can prioritise analyst files; the analyst remains responsible for fundamental and client-specific judgement.

Write the bake-off conclusion with the metric, baseline, fold uncertainty, tuning budget, threshold, calibration result and the model you would refuse. The historical small-company panel can support a local operational decision. It cannot establish a universal ranking of classifiers or future classification quality.
