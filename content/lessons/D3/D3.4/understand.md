# Random forests

## Average different views of an unstable tree

A single quality-classification tree changes when ten companies are removed. A random forest builds many bootstrap trees, and at each split considers a random subset of features. Their averaged probability can be less variable than one greedy tree:

$$
\hat p(x)=\frac{1}{B}\sum_{b=1}^{B}p_b(x).
$$

Bootstrap sampling provides different training data and random feature subsets reduce correlation between trees. Both forms of randomness must have a seed for reproducibility. Averaging does not make the trees unbiased or correct: if every tree uses a leaked field, the forest is systematically wrong.

## Out-of-bag evaluation

For a bootstrap sample, about one-third of original rows are omitted on average. Trees that did not train on row $i$ provide its out-of-bag (OOB) prediction:

$$
\operatorname{OOB}_i=\ell\left(y_i,\frac{1}{|\mathcal T_i|}
\sum_{b\in\mathcal T_i}p_b(x_i)\right),
$$

where $\mathcal T_i$ is the set of trees that omitted row $i$. This is an internal check with no extra validation split. In panel data it is insufficient on its own. A tree can omit quarter 2023-Q2 of an issuer but train on its 2023-Q1 and Q4 rows. The company identity is still familiar, and future quarters can appear in another bootstrap role.

Use company-grouped OOB or, more defensibly, a later time holdout. OOB is a useful training diagnostic, not the final answer to a time-dependent claim.

## Average votes and probabilities

Tree probabilities 0.2, 0.7 and 0.8 average to approximately 0.567. A 0.5 threshold produces class one. A different threshold can be chosen for class cost and alert capacity. The forest class must not be confused with the calibration of the averaged number.

Random forests can output uncalibrated probabilities because the tree votes and leaf estimates are biased by depth, minimum samples and bootstrap. A separate calibration plot or validation mapping is required before the average is described as "chance".

## Feature importance has biases

Mean decrease in impurity sums reductions over every tree. Continuous and high-cardinality features receive many split opportunities and can rank above a genuinely useful low-cardinality field. Permutation importance, computed on held-out or grouped data, measures the loss increase after shuffling a feature. Correlated predictors can still divide the apparent importance.

Stability can be assessed by comparing importance ranks across model seeds and time folds. A variable whose rank is top in one fold and twentieth in another should not be presented as a stable investment factor.

## Why forests improve variance

The variance of an average falls when components are independent. For correlated quantities, the reduction is limited. Trees in a random forest may share the same strong field and the same company history, so they are not independent economic evidence. More trees generally reduce Monte Carlo noise, but they do not create a new data-generating regime or remove an outcome leak.

Tune forest depth, minimum leaf size, feature subset and class weighting with nested or inner CV. A large number of trees may be computationally cheap only after the size of the training and prediction service is known.

## A stable but bounded model

The forest can be useful for first-pass classification because its probability is less fragile than a single tree. Research should report OOB as a supplementary result, a later held-out score, calibration, class baseline, and both impurity and permutation evidence.

The ensemble does not reveal a single causal path to company quality. It offers a repeatable model vote across many sample-specific rules. Analysts can use it to prioritise review, while the reasons and thresholds remain subject to data quality, company context and the investment process.

## Do not confuse OOB with a later market

For an Alden 2024-Q2 row, identify which trees omitted that row and which of them trained on Alden in 2024-Q1 or 2024-Q3. Count the latter as a company-familiarity exposure even though the exact row is out of bag. Build a separate final period after the model was fitted to provide the intended chronology test. On that period, compare averaged Brier score, calibration and permutation importance. This gives the forest two different questions: internal bootstrap stability and later-company performance. The office should not merge their answers into one OOB number.

Keep the number of trees large enough that changing the seed does not change the score materially. More trees reduce Monte Carlo variation in this fitted forest but cannot create independent company groups.
