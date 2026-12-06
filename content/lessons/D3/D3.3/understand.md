# Decision trees

## Impurity defines a local question

The analysts' quality checklist is a sequence of yes-or-no questions. A decision tree can derive such questions from observations, but it chooses greedily and is sensitive to small data changes. In a binary classification node, Gini impurity is

$$
G=1-\sum_{c}p_c^2.
$$

A pure node has impurity zero. A node split equally between two classes has $G=0.5$. The gain from a proposed left/right split weights the child impurities by their sample sizes:

$$
\Delta G=
G_{\text{parent}}

-\frac{n_L}{n}G_L
-\frac{n_R}{n}G_R.
$$

The tree chooses the candidate with the largest immediate gain. It does not prove that the sequence is globally optimal.

## Calculate a visible split

Left labels are $[0,0,1]$ and right labels are $[1,1]$. The parent has three zeroes and two ones, so

$$
G_{\text{parent}}=1-\left[(3/5)^2+(2/5)^2\right]=0.48.
$$

The left impurity is $1-[(2/3)^2+(1/3)^2]=4/9$. The right impurity is zero. Weighted child impurity is $(3/5)(4/9)=0.2667$, leaving gain about 0.2133. The split separates all right-node positives but leaves one positive on the left.

Entropy is another impurity:

$$
H=-\sum_c p_c\log_2p_c.
$$

Both measures rank many splits similarly, but the Gini and entropy values are not interchangeable. The test must specify which criterion the model uses.

## Pruning controls instability

An unpruned tree can continue until leaves are pure, building branches for individual companies or regimes. Pruning removes branches whose validation improvement is too small. Common controls are maximum depth, minimum leaf size, minimum impurity decrease and cost-complexity pruning.

These controls trade bias against variance. A shallow stump is stable but may miss interactions. A deep tree can fit them and a large amount of noise. Select the control through time-aware validation, with the same rare-event or regression metric used in deployment.

## Thresholds and high-cardinality features

A numerical threshold is a model decision at one value, such as interest cover below 2.0. Continuous or high-cardinality fields provide many candidate cut points. A tree can select an isolated company identifier-like code and appear to explain much. Impurity importance therefore favours fields with more split opportunities and should not be treated as a causal ranking.

Categorical one-hot values, missingness and sector identifiers need defined encodings. An unseen sector must take the appropriate branch policy; silently treating it as the reference can be unsafe.

## A tree is readable, not stable

Removing ten companies may change the root split and every branch. The readability of one rule can give false confidence. Compare trees from fold or bootstrap samples, and report how often each feature and threshold appears. A forest or boosted ensemble may improve generalisation at the cost of a single local explanation.

The threshold must also be checked against domain knowledge and measurement support. A one-decimal cut around 1.9999 can be numerically precise but meaningless when the input ratio is rounded or restated. Use a tolerance or avoid a fragile operational boundary.

## A responsible checklist

The model can translate a quality checklist into testable splits, expose surprising interactions and identify segments for analyst inspection. It should not be read as a list of economic causes. The split is chosen to separate the observed target under the validation procedure.

Report tree depth, minimum leaf count, fold scores, class balance and pruned structure. For a watch list, show the leaf base rate and the number of companies in each leaf so a rare event does not receive false certainty. A prediction remains supporting research, not autonomous downgrade advice.

## Challenge the threshold with a few rows removed

Take the first fitted split, remove a fixed number of companies one at a time, and refit the stump. Record the new feature and threshold. If a payout-cover cut at 1.98 becomes a debt cut at 2.1 under ordinary resamples, the readable rule is sample sensitive. A pruned tree can still be useful, but its leaf should be described as a historical grouping rather than an immutable policy. Inspect leaf sample sizes and class rates as well as the root question; a pure leaf containing two companies cannot support an investment-wide statement.

The candidate split should also be tested with a one-observation threshold perturbation: move the boundary to the nearest rounded input and show whether the child labels change. Fragile precision at an accounting-data boundary belongs in the pruning decision and analyst note.
