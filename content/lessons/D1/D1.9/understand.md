# Model interpretability

## Explanations answer different questions

Eleanor asks what a model used to reject or promote a company. "The algorithm says so" is not acceptable because the explanation must connect model output to auditable evidence. Interpretability tools answer descriptive questions about a fitted model; they do not automatically reveal a causal mechanism in the business.

**Permutation importance** measures how much held-out loss worsens when one feature's values are randomly reordered:

$$
I_j=
L(f(X_{\pi(j)}),y)
-
L(f(X),y).
$$

The same loss and validation sample are used. A positive value means the fitted model relied on that feature or information correlated with it. It is not the amount of economic effect from changing the real fundamental. If covenant headroom and debt-to-equity carry the same information, permuting one may leave the other to cover for it.

## A loss increase can be tested

Suppose baseline validation log loss is 0.35. After repeated permutations of payout cover, the losses are 0.41 and 0.43. Mean permuted loss is 0.42, so importance is $0.42-0.35=0.07$. A negative importance can occur when shuffling happens to improve noisy validation performance; repeated permutations and intervals help show instability.

Permutation must preserve the relevant group or time structure if exchangeability is not global. Shuffling every quarter independently can create a feature value from a different regime and company. Group permutations, conditional permutations or repeated holdout analysis can provide a more plausible challenge, but each has assumptions.

## Partial dependence and ICE

Partial dependence (PDP) averages model predictions as one feature is fixed to each grid value and the other rows retain their observed values:

$$
\operatorname{PD}_j(z)=\frac{1}{n}\sum_{i=1}^{n}f(x_{i,-j},z).
$$

It is an average relationship in the fitted model. Individual conditional expectation (ICE) plots the same path for one company rather than averaging it. A flat PDP with diverse ICE curves is possible; opposite company responses can cancel. Reporting only the average hides structure.

These curves are meaningful mainly within the observed support. If the model was trained with payout cover between 0.6 and 4.0, a PDP at 10.0 is an extrapolation created by the plotted grid. A curve can show a sharp cliff at the point where a few observations exist, which is a data support warning rather than an economic law.

## Implausible combinations

Setting leverage to a high value while retaining low-risk sector and covenant variables creates a synthetic row that may never occur. PDP's average over observed combinations can mislead. Correlated features can also absorb importance from one another. A model with a smooth chart can have no legitimate counterfactual interpretation.

Impurity importance for trees is not the same as permutation importance and is biased toward continuous or high-cardinality split candidates. Analysts should prefer the held-out permutation comparison when prediction importance is the question and inspect both the magnitude and stability.

## Explain the decision without inventing causation

An explanation note can say: "The model's validation loss increased 0.07 after payout cover permutation; its PDP plateaus above 2.0, and the ICE curves differ across sectors." It cannot say: "Increasing payout cover will reduce the probability of a cut by 20 percentage points." That latter sentence treats a predictive association as a controlled intervention.

Local explanations need the original input, feature version and probability. If a vendor file changes units, the explanation for last quarter cannot be replayed. A complete model card should also show where the explanation fails: sparse feature ranges, correlated inputs and the metric sensitivity.

## The investment committee's use

The tools help inspect whether the fitted model uses a plausible research story and whether predictions change in obvious cases. They can identify a post-event field that should never have been influential, a direction that contradicts domain expectations or a subgroup whose response differs. They can trigger a model audit.

They do not establish economic causality, future profit or suitability. A transparent-looking graph can be overconfident. The firm should pair explanations with out-of-time performance, calibration, baseline comparison and an explicit statement that the curve is a property of the fitted model. The final authority for a company or client decision remains the investment process, not the feature chart.

## A review-page check

Create one PDP point at a time and preserve the actual companies that contributed to the average. Beside it, plot the ICE dispersion. If payout cover has high permutation importance but all dispersion appears in one sector, the model may be relying on a narrow group. Repeat importance with a grouped permutation rather than assuming every company-quarter is exchangeable. These checks turn interpretability from an attractive chart into a diagnosis of where the fitted explanation is stable and where the firm should ask for more data.
