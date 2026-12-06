# Ridge regression

## Shrink coefficients, do not select them away

Forty financial fundamentals can be correlated. Ordinary least squares may give a large positive coefficient to one leverage ratio and a large negative one to a close substitute, then reverse the pair on the next quarter. Ridge regression adds an L2 penalty so the fitted coefficients are smaller and more stable.

For model matrix $X$ and outcome $y$, ridge minimises

$$
\lVert y-X\beta\rVert_2^2+\lambda\lVert\beta\rVert_2^2.
$$

Its closed form, when the intercept is handled separately and the $p$ predictors are standardised, is

$$
\hat\beta_\lambda
=(X^\top X+\lambda I)^{-1}X^\top y.
$$

The larger $\lambda$, the more coefficient magnitudes are pulled toward zero and training fit usually weakens. Ridge rarely sets a coefficient exactly to zero. It stabilises a group of correlated variables; it does not provide an analyst shortlist.

## Scale and the intercept

The penalty is not invariant to units. A million-pound revenue coefficient and a leverage-ratio coefficient should not be compared under the same raw L2 size. Standardise predictors in the training fold before fitting. Keep the intercept unpenalised, or equivalently centre $X$ and $y$ and fit it back. Otherwise the "shrinkage" changes the meaning of the baseline outcome.

For a one-feature training design $X=[1,1]^\top$, target $[1,3]$ and penalty 2, the numerator $X^\top y=4$ and denominator $X^\top X+\lambda=4$, so the coefficient is 1. Without a separate intercept this one-row system is a minimal arithmetic demonstration, not an economic specification.

## A regularisation path

A path contains values of $\lambda$ from small to large and the fitted coefficients or validation loss at each. With correlated fundamentals, coefficients should generally shrink smoothly. Cross signs or abrupt swings at small penalties reveal instability; at large penalties the model approaches a constant intercept and can be underfit.

Choose $\lambda$ by nested or at least inner cross-validation. The final test should not decide among a path of 30 penalties. A reproducible result can store the mean, standard deviation and selected index for every fold, not just a winning value.

## Bias-variance and Bayesian interpretation

Ridge accepts a little bias to reduce coefficient variance. It is helpful when the goal is predictive stability and variables are expected to share shrinkage. As $\lambda$ rises, the bias can become too large and both training and validation error worsen.

In a Bayesian linear model, a zero-mean Gaussian prior on coefficients and Gaussian errors yields a ridge-like posterior mode. The prior standard deviation encodes a shrinkage belief. This is an interpretation of a statistical model, not proof that market coefficients are Gaussian. A different likelihood or prior produces a different penalty.

## Where ridge can fail

Ridge keeps every feature. If 40 vendor fields contain duplicate post-event variables, it can assign stable but still leaked coefficients. If the target relationship changes, stable averaging across periods can conceal a poor later fit. If an omitted category explains leverage and margin, shrinkage does not remove confounding.

Correlated rows in a company-quarter panel make coefficient stability harder to estimate. A path should be assessed with time-aware folds so repeated issuers and accounting regimes remain under the same boundary.

## Report the tradeoff

For the selected penalty, report train and held-out loss, baseline loss, penalty, coefficient ranges and how much the coefficients change across folds. If all coefficients collapse to nearly zero, the model may be barely outperforming an intercept. Conversely, low lambda and wild coefficients suggest that ridge is not solving the instability at the selected scale.

A ridge model can support a research forecast and a more stable narrative about several fundamentals. It cannot identify which single factor is causal, and the shrinkage toward zero does not mean the factors have no economic role. The output is a predictive fit bounded by the validation period and training distributions, not a private-client recommendation.

## Read the path, not the best cell

Plot coefficient magnitude and fold loss against the same logarithmic penalty scale. A small penalty may show opposite large coefficients for debt and another leverage ratio; a useful ridge region will bring their absolute values into a plausible band while validation loss remains stable. Stop treating the coefficient at the eventual winning cell as self-validating. Inspect the neighbouring cells above and below it, and record whether the selected penalty changes by an order of magnitude when one fold is omitted. That sensitivity is the operational meaning of a "stable" ridge model.
