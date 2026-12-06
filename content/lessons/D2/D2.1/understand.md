# Linear regression from scratch

## Fit a conditional line

Tobias wants next year's operating margin estimated from a small set of fundamentals before any machine-learning library is used. Start with one predictor and see exactly what "fit" means. A model matrix $X$ contains a column of ones for the intercept and one column for the predictor. Ordinary least squares selects $\hat\beta$ to minimise the squared residual sum.

The objective is

$$
L(\beta)=\frac{1}{2}\lVert y-X\beta\rVert_2^2.
$$

Setting its gradient to zero gives the normal equations:

$$
X^\top X\hat\beta=X^\top y,
\qquad
\hat\beta=(X^\top X)^{-1}X^\top y
$$

when $X^\top X$ is invertible. In real code a least-squares solver or pseudo-inverse is preferable because it handles conditioning and rank deficiency more reliably than an explicit inverse.

The intercept is a predicted outcome at a zero predictor. The slope is the change in predicted outcome for a one-unit predictor increase. For a scaled or logged feature, one unit no longer has the original economic meaning. Report its transformation.

## A visible fit

For $(x,y)$ pairs $(1,3)$, $(2,5)$ and $(3,7)$, the data lie on $y=1+2x$. The design matrix is

$$
X=\begin{bmatrix}1&1\\1&2\\1&3\end{bmatrix}.
$$

The solver returns intercept 1 and slope 2. The line perfectly predicts these three points, but a perfect training fit is not evidence for company margins next year.

If the $x$ values are identical, a slope cannot be identified separately from an intercept. The solver can return a minimum-norm coefficient, but the model should reject that unsupported request. Mismatched vectors, non-finite values and a sample with fewer than two distinct predictors must fail clearly.

## Gradient descent reaches the same objective

The gradient of the half squared loss is

$$
\nabla_\beta L=X^\top(X\beta-y).
$$

Starting from $\beta_0$, one update is

$$
\beta_{t+1}=\beta_t-\eta\nabla_\beta L(\beta_t),
$$

where $\eta$ is the learning rate. Scale the columns first; unscaled revenue and ratios can make the curvature differ by orders of magnitude. Too large a step can diverge. Too small a step wastes iterations. The normal-equation calculation is useful for a small visible case, while gradient descent teaches the iterative mechanism used in larger or streamed estimation.

## Assess predictions, not memorised lines

Fit coefficients on train rows and evaluate on a later company-quarter holdout. Compute RMSE, MAE and $R^2$:

$$
R^2=1-\frac{\sum_i(y_i-\hat y_i)^2}{\sum_i(y_i-\bar y_{\text{train}})^2}.
$$

The $R^2$ denominator is the baseline using the training mean. Negative test $R^2$ is possible and means the fitted line performs worse on squared error than that mean. For a margin target, report RMSE in percentage points and MAE so the scale is explicit.

Outliers matter. Squared error gives a GBP-denominated restatement or a 60% margin shock more influence. Inspect residuals by company and period. A robust method or transformed target can be considered, but the change belongs inside the validation process.

## The meaning of a coefficient

The fitted line estimates an association conditional on this one predictor and the represented sample. It does not establish that changing interest cover will cause next year's margin to move. Accounting choices, capital structure and sector can jointly determine both.

Prediction and inference ask different questions. The model can be useful for a rough expected margin if it generalises; the slope does not become a policy lever. Extrapolating from debt ratios of one or two to a new ratio of ten is especially weak because no nearby training evidence supports the line.

## A responsible result

Return the intercept and slope with validation details, not a graph alone. Compare the held-out RMSE against last year's margin or the training mean. State the range of $x$ on which the line was trained and any influential residual. The learning process is complete only if the player can reproduce the independent arithmetic and reject singular input.

Regression supplies an interpretable estimate, not a guarantee. Margin prediction can support analyst prioritisation, scenario comparison and question generation. It cannot replace review of the accounts or authorise an investment action. A future regime can change the relationship even when all historic calculations are correct.

## A line to check in the notebook

On $x=[1,2,3]$ and $y=[3,5,7]$, calculate the two residual sums by hand: every residual is zero and the design rank is two. Now change $y$ at the middle row to 4 and solve again. The line will move, and the residual sign tells you whether the least-squares objective has traded accuracy at one point for the average squared error. This numerical perturbation is more useful than accepting a library output, because it exposes how influential observations shape the conditional fit before the held-out test is considered.
