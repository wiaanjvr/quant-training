# Polynomial regression and model complexity

## Add flexibility explicitly

Company size and profitability can be curved. A linear slope may miss a peak, so a polynomial basis expands one scaled predictor into powers:

$$
\phi_d(x)=\left[1,x,x^2,\ldots,x^d\right].
$$

Regression on that basis is still linear in the fitted coefficients. The model becomes flexible because the inputs are nonlinear functions of $x$. For a symmetric sample, centring the predictor before building powers preserves a clear support and reduces correlation among terms. For unequal ranges, scale it by a training-only range or standard deviation.

Degree is a model-complexity decision. A degree-zero model predicts a constant, degree one a line, degree two a quadratic and so on. Training loss cannot be the selector: with distinct points and enough terms, a polynomial can interpolate every observed target.

## A visible basis

For standardised $x=-1,0,1$ and degree two, the design rows are

$$
\begin{bmatrix}
1&-1&1\\
1&0&0\\
1&1&1
\end{bmatrix}.
$$

Fitting $y=1+x^2$ returns coefficients $[1,0,1]$. The coefficient on $x^2$ has a model-specific meaning after standardising: it does not equal a direct company-size unit.

A degree-ten fit to a few dozen companies will usually have much smaller training error than degree two. At the ends of the support, small input movements can create large oscillations. Outside the observed range the curve is unvalidated and can predict a negative margin or an implausible positive level.

## Validation chooses complexity

Predefine candidate degrees, fit them through identical time-aware folds and compare mean validation loss and fold dispersion. The choice

$$
d^\star=\arg\min_{d\in\{0,1,\ldots\}}
\operatorname{CVLoss}_d
$$

is valid only if the degrees and the final test boundary were fixed without using the test outcomes. A one-standard-error or simplicity tie-breaker can choose the lower degree when gains are uncertain. The preference is a policy, not a theorem.

Splines are a related basis: they use local low-degree polynomials joined at knots. They can fit a bend without making the tail a tenth-degree global curve. Knots, degree and penalty are still hyperparameters that belong inside validation.

## An operating-margin example

Small and very large firms may have lower margins, with a peak at intermediate scale. A quadratic captures the broad shape. If the data contain only firms on the increasing side of the curve, a fitted quadratic turn can move arbitrarily outside the range. The model has not demonstrated the decline; the basis has only created the possibility.

Check predictions at the minimum and maximum training $x$, at a representative grid and just outside the support. A curve that changes signs or produces impossible margins there should not be accepted merely because the inner CV mean is slightly lower. Use domain constraints, a monotone alternative or report the permitted prediction range.

## Failure modes and support

High-degree features are highly correlated. Scaling and stable solvers help numerically, but they cannot create independent information. A condition number can warn about instability; coefficient signs can swing when one company moves.

The training and validation relationship may also differ through regime. A degree-three model chosen in a low-rate era can look like a smooth law but encode a historic cross-section. More recent folds deserve explicit inspection.

## A practical selection object

For each degree record coefficient count, train loss, validation mean and validation dispersion. Select the simplest adequate degree, refit it only on the intended training side and score the untouched period. Return a `support` object containing the minimum and maximum $x$ seen in training. If a later input is outside that interval, flag an extrapolation rather than pretending the prediction is equally tested.

Complexity has an operational cost. More terms make interpretation and monitoring harder. A gain must be repeatable and large enough to support that cost in a model that is used for research prioritisation, not for an autonomous return claim.

## Honest conclusion

A well-chosen curved model can be useful when the business relationship is expected to bend and the validation supports the added form. It does not establish that the company-size effect is structural or permanent. It can still be confounded by sector and accounting. The final note should show the curve, support, baseline, chosen degree, time evidence and the most implausible edge prediction.

Do not turn a mathematically valid interpolation into a future investment promise. The task is to choose a testable representation under uncertainty, with a warning whenever a new company lies outside what the model has learned.
