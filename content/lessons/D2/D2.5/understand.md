# Lasso and Elastic Net

## Penalties that create different shapes

Analysts want to know which of forty fundamentals the model actually uses, but a sparse coefficient vector can be unstable when inputs overlap. Lasso uses an L1 penalty and can set coefficients exactly to zero. Elastic Net mixes L1 and L2 penalties. For standardised predictors, a useful objective is

$$
J(\beta)=
\frac{1}{2n}\lVert y-X\beta\rVert_2^2
+
\lambda\left[
\rho\lVert\beta\rVert_1
+
\frac{1-\rho}{2}\lVert\beta\rVert_2^2
\right].
$$

$\rho=1$ is lasso and $\rho=0$ is ridge. Intermediate values retain L1 sparsity with some ridge-like stability. A coordinate-descent update uses the soft-threshold operator

$$
S(z,\lambda)=\operatorname{sign}(z)(|z|-\lambda)_+.
$$

For a unit-scaled one-feature model, correlation $z=2.0$ and lasso threshold 0.5 give coefficient 1.5. Correlation 0.2 is moved to exactly zero.

## Sparsity is attractive, but not neutral

Two correlated quality ratios may contain nearly the same information. Pure lasso can choose one, then the other under a nearby resample. The selected coefficient is not a stable statement that the discarded variable is irrelevant. Elastic Net is more likely to keep or exclude correlated variables together, though it does not remove the need to check folds.

The analyst's request for "the five factors the model relies on" should be translated into a predictive and operational goal. An exact five-variable set can be selected on each fold, but a field that appears in only two sets should not be presented as established. Selection frequency, coefficient signs and model scores should be read together.

## Feature selection and inference

A lasso zero is not a p-value. Refit ordinary least squares on only the variables selected by lasso and then quoting ordinary coefficient standard errors ignores the selection event. Post-selection inference requires special methods and assumptions; it is not provided by the second OLS fit.

For prediction, select $\lambda$ and $\rho$ by cross-validation inside a separate outer boundary. If the desired model is sparse, compare with a stable fixed analyst shortlist and with ridge. A non-sparse model can still be better for a watch list if it is calibrated and maintainable.

## Stability across time

Suppose return on equity is selected in six of six expanding folds, debt in five and cash conversion in two. The first two have stronger selection evidence. Cash conversion may still be economically important, but the current model's statement about it is unstable. Check missingness, sector mix and changing accounting classifications before deleting it on purely numerical grounds.

Bootstraps can show variable selection frequency, but company-quarter dependence means a simple row bootstrap can overstate precision. Group resampling and fixed time folds give a different, often broader, view.

## Elastic Net path

A path in $\lambda$ starts with many coefficients near an unpenalised fit and progressively shrinks. Elastic Net's $\rho$ controls the blend. Scale predictors, preserve a reference coding and keep the intercept outside the penalty. Do not compare raw coefficient magnitudes from differently scaled versions.

A validation curve may identify one region where a mean score improves while the selected set remains similar. That region is more operationally attractive than a narrow exact optimum with changing features. A one-standard-error rule can implement the preference for less selection sensitivity.

## How Vale & Harrow can use it

The model can produce a concise shortlist for analysts, provided that the shortlist includes the selection frequency and the unreviewed alternatives. The lasso's zeros should be described as "not selected by this fitted procedure," not "economically irrelevant." The Elastic Net's grouped retention should be described as shrinkage and stability, not proof of a joint causal factor.

Hold out later periods, compare with ridge and the baseline, and calibrate classification probabilities separately if needed. The task is to build a sparse predictive model whose selection does not change at random. It is not to turn variable selection into an investment thesis without further evidence.

## A selection grid to replay

For the same standardised data, draw lasso paths at $\rho=1$ and Elastic Net paths at $\rho=0.5$. Count non-zero fields at each penalty and retain the selected names for each expanding time fold. A smooth path where correlated fundamentals enter together is more useful than a single optimum in which one ratio appears by chance. The final shortlist should include the penalty, l1 ratio, fold frequency and the baseline loss. Removing a selected name during review must be a stated economic decision followed by new validation, not an edit hidden after the score was calculated.
