# XGBoost, LightGBM and CatBoost

## Different engineering around boosted trees

Three contractors recommend different boosting libraries. The common question is not which logo is fastest on a generic benchmark, but which complete procedure behaves reliably on Vale & Harrow's company-quarter data. The libraries implement boosted trees differently and their defaults are not neutral.

XGBoost uses a regularised objective with second-order gradient and Hessian information. For a candidate split with child gradient sums $G_L,G_R$, Hessian sums $H_L,H_R$, L2 penalty $\lambda$ and minimum-gain penalty $\gamma$, a simplified split gain is

$$
\operatorname{gain}
=\frac12\left[
\frac{G_L^2}{H_L+\lambda}
\frac{G_R^2}{H_R+\lambda}
-
\frac{(G_L+G_R)^2}{H_L+H_R+\lambda}
\right]-\gamma.
$$

The parent penalty is part of the third term, and a split needs to exceed $\gamma$. Second-order information helps approximate the loss locally. It does not remove target leakage or prove a useful economic relation.

## LightGBM and histogram growth

LightGBM bins continuous values into histograms to make split search fast. Leaf-wise tree growth repeatedly expands a promising leaf, while depth- and leaf-count controls limit asymmetry. Leaf-wise growth can reduce loss quickly but overfit sparse or small panels if the leaf budget is too large.

Histogram choices trade exact split position for speed. Very coarse bins can hide a meaningful financial threshold; very fine bins cost memory and expose extra small-sample splits. The same evaluation metric and date folds should be used when comparing these choices.

## CatBoost and categorical variables

CatBoost handles categorical predictors with ordered target statistics rather than a pre-fitted one-hot matrix. Its ordered-boosting scheme reduces a categorical encoding's use of a row's own target. That is a leakage defence, but it is not a substitute for a valid as-of source, and category statistics may still cross a company or time boundary if preprocessing is misused.

Sector or exchange categorical data are realistic candidates. Client identifiers, current watch-list labels or a category with a post-event definition are not. A library's category encoder cannot infer the economic role of a field.

## A fair bake-off

All libraries need identical:

- observations and target definition;
- time or group folds;
- preprocessing pipeline;
- metric and class weighting;
- random seeds and trial count;
- stopping rule and runtime or resource budget.

If one library receives 200 tuned trials and another receives 20, the larger search has more chance to select validation noise. If defaults use different depth and learning rates, differences combine algorithm and search, not merely implementation.

For visible child sums $G_L=2$, $H_L=2$, $G_R=1$, $H_R=1$, with no penalty, both sides split exactly in proportion to gradient and Hessian, so the simplified gain is zero. Add a different partition or penalty and recalculate; the objective rewards a useful change from the parent, not large raw totals.

## Validate the score difference

A fold mean difference of 0.001 with fold-to-fold spread 0.02 is not a convincing reason to migrate. The paired differences across identical folds are the evidence. Calibration, alert capacity, training time and prediction latency may matter more than the small score rank.

Multiple tuning trials can make the leaderboard optimistic. For a serious comparison, perform nested CV or a final untouched calendar period around each library's tuning procedure. Store library versions and deterministic controls because training results can change with the software build.

## Choosing a library

The firm's choice can be XGBoost for mature controls, LightGBM for scale, or CatBoost for strong categorical handling, but that sentence needs evidence from its own process. It can also be "none yet" if the model gain lies within noise or the operating deployment is harder.

The output is a bounded model-engineering decision. A library's historical score is not proof of future investment value, and its ordered or histogram mechanism does not turn a classifier into an autonomous decision-maker. Research support still needs calibration, reviewable reasons and a model owner.

## Name the difference a library is making

For the three libraries, retain the selected depth, leaves, learning rate, category handling and second-order regularisation beside each fold score. A LightGBM speed gain created by leaf-wise growth is not the same comparison as CatBoost with ordered categories, and a XGBoost result with a different trial budget is not evidence of engine quality. Separate model-configuration effects from implementation effects. Before production, replay one fold with each saved configuration and seed; a version or nondeterministic histogram change should appear in the report rather than being hidden behind a refreshed leaderboard.
