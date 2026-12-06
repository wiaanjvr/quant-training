# K-nearest neighbours

## Neighbours are defined by the feature space

Tobias often asks which past companies a new one resembles. K-nearest neighbours (KNN) implements that limited analogy: choose a distance, find the $K$ closest training observations and predict from their outcomes. For classification, use a vote:

$$
\hat y=\operatorname{mode}\{y_i:i\in\mathcal N_K(x)\}.
$$

For regression, use a mean or another weighted response. A weighted vote can let closer neighbours count more, but the weight rule and $K$ still require validation.

The most common distance is Euclidean:

$$
d_2(x,z)=\sqrt{\sum_j(x_j-z_j)^2}.
$$

It compares raw numeric units. Revenue in millions dominates a one-unit debt ratio unless the predictors are standardised. Scaling defines what "similar" means; the correct fit uses training-fold means and standard deviations, then transforms later queries.

## A visible company analogy

Consider query $[1,0]$ with training features:

- `[0, 0]`, quality;
- `[1, 1]`, quality;
- `[9, 9]`, weak.

With $K=3$, all three rows vote two quality to one weak. With $K=1$ the first row is nearest. Ties should have an explicit rule, such as choosing the more distant or class-order rule only after domain review. For a two-class vote, an odd $K$ avoids a simple equal-vote tie, but it is not a substitute for probability and cost calibration.

Distance metrics are modelling choices. Manhattan distance counts absolute coordinate changes. Minkowski interpolates; a weighted metric can represent analyst priorities. A poor choice can call two companies close because both are large while ignoring their cash conversion.

## Scaling and missing values

Fit the scaler, imputer and any domain transformations only on the training side. Query rows must pass through exactly those objects. KNN cannot automatically handle missing features unless an imputation and metric are defined. A missingness indicator may be informative, but a raw imputed value and indicator together need consistent scale.

Categorical sectors require a meaningful encoding. One-hot indicators can make the sector difference one or two units, while continuous standardised ratios vary widely. Mixed-type distances or Gower distance can be preferable, but those options must be taught and tested before production use.

## The curse of dimensionality

In many dimensions, almost every point becomes relatively far from the query. Neighbour distances become similar, and $K$ rows may be no longer economically analogous. Feature selection or a domain-constructed low-dimensional representation can help, but selection must occur inside time-aware validation.

Panel leakage matters. Do not let a company's later quarter be one of its past nearest neighbours in a forecast exercise. Restrict the search index by as-of date and validate on whole groups or later periods.

## Choose K by evidence

Small $K$ captures local structure but is noisy. Large $K$ smooths towards a global or majority prediction and increases bias. Evaluate a predefined set of $K$ values on the same folds and metric. Inspect the identities and distances of neighbours for edge cases. A model with slightly better score at $K=17$ may be less useful than $K=7$ if none of the 17 returns are close in an analyst's view.

KNN is often transparent because the firm can show the actual comparator companies. That is a benefit and a risk: an impressive company name is not proof that its outcome repeats. The algorithm has matched a feature vector, not a complete investment thesis.

## Honest interpretation

A neighbour vote can prioritise a file for review: "three nearest available issuers had quality downgrades." It cannot assert that the same downgrade will occur, that the query is identical, or that the distance captures every material fact. The metric, scaling, date boundary and $K$ must stay in the report.

Use a baseline rule and compare later periods. KNN's computational cost grows with the search set; approximate indexing and update rules create their own reproducibility requirements at scale. For a small, well-curated universe, the transparent analogies may justify that cost for research support. They still do not autonomously authorise an investment or client decision.

## Inspect the analogue list

For one query, print each nearest issuer with scaled distance and class. If two quality labels are close and one weak label lies only slightly farther away, a change from $K=1$ to $K=3$ can reverse the vote. That reversal is useful evidence about locality. Check that the neighbours were publicly observable at the query date and do not include a later quarter of the same company. When the list contains no economically comparable business, changing $K$ cannot repair the feature definition; the appropriate result is to refine the representation or keep the analyst review manual.
